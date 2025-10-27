from fastapi import FastAPI, APIRouter, HTTPException, Depends, UploadFile, File, Form, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import numpy as np
from PyPDF2 import PdfReader
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import os
import uuid
import logging
import io
import traceback
import llm  # now uses gemini-2.5-flash
from contextlib import asynccontextmanager

# --------------------------------------------------------------------------
# Load environment variables
# --------------------------------------------------------------------------
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

# --------------------------------------------------------------------------
# MongoDB setup
# --------------------------------------------------------------------------
mongo_url = os.getenv("MONGO_URL")
db_name = os.getenv("DB_NAME")

if not mongo_url or not db_name:
    raise RuntimeError("MONGO_URL and DB_NAME must be set in .env")

client = AsyncIOMotorClient(mongo_url)
db = client[db_name]


async def ensure_indexes():
    """Create necessary MongoDB indexes for performance."""
    await db.users.create_index("email", unique=True)
    await db.documents.create_index([("user_id", 1), ("type", 1)])
    await db.chats.create_index("user_id")

# --------------------------------------------------------------------------
# Embedding model (loaded once globally)
# --------------------------------------------------------------------------
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# --------------------------------------------------------------------------
# JWT config
# --------------------------------------------------------------------------
JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET must be defined in .env")

JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_DAYS = 7

# --------------------------------------------------------------------------
# Security, uploads, and logging
# --------------------------------------------------------------------------
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
security = HTTPBearer()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("app")

# --------------------------------------------------------------------------
# Lifespan management
# --------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await ensure_indexes()
        yield
    finally:
        client.close()


app = FastAPI(lifespan=lifespan)
api_router = APIRouter(prefix="/api")

# --------------------------------------------------------------------------
# Models
# --------------------------------------------------------------------------
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TokenResponse(BaseModel):
    token: str
    user: User


class Document(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    type: str
    filename: str
    chunks: List[dict]
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DocumentResponse(BaseModel):
    id: str
    type: str
    filename: str
    uploaded_at: datetime


class ChatMessage(BaseModel):
    role: str
    content: str
    score: Optional[int] = None


class Chat(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    messages: List[dict]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ChatStartResponse(BaseModel):
    questions: List[str]


class ChatQueryRequest(BaseModel):
    message: str


class ChatQueryResponse(BaseModel):
    response: str
    score: Optional[int] = None
    citations: Optional[List[str]] = None


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def create_jwt_token(user_id: str, email: str) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(days=JWT_EXPIRATION_DAYS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_jwt_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    return verify_jwt_token(credentials.credentials)


def extract_text_from_pdf(file_content: bytes) -> str:
    try:
        pdf_reader = PdfReader(io.BytesIO(file_content))
        return "".join([page.extract_text() or "" for page in pdf_reader.pages]).strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading PDF: {e}")


def chunk_text(text: str, chunk_size: int = 500) -> List[str]:
    words = text.split()
    return [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]


# --------------------------------------------------------------------------
# Auth Routes
# --------------------------------------------------------------------------
@api_router.post("/auth/signup", response_model=TokenResponse)
async def signup(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_pw = bcrypt.hashpw(user_data.password.encode(), bcrypt.gensalt()).decode()
    user = User(email=user_data.email)
    user_doc = user.model_dump()
    user_doc["password_hash"] = hashed_pw
    user_doc["created_at"] = user_doc["created_at"].isoformat()

    await db.users.insert_one(user_doc)
    token = create_jwt_token(user.id, user.email)
    return TokenResponse(token=token, user=user)


@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user_doc = await db.users.find_one({"email": user_data.email})
    if not user_doc or not bcrypt.checkpw(user_data.password.encode(), user_doc["password_hash"].encode()):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user = User(
        id=user_doc["id"],
        email=user_doc["email"],
        created_at=datetime.fromisoformat(user_doc["created_at"]),
    )
    token = create_jwt_token(user.id, user.email)
    return TokenResponse(token=token, user=user)


# --------------------------------------------------------------------------
# Document Routes
# --------------------------------------------------------------------------
@api_router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    type: str = Form(...),
    current_user: dict = Depends(get_current_user),
):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    content = await file.read()
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File must be under 2MB")

    if type not in ["resume", "jd"]:
        raise HTTPException(status_code=400, detail="Type must be resume or jd")

    # Replace existing file of same type
    await db.documents.delete_one({"user_id": current_user["user_id"], "type": type})

    text = extract_text_from_pdf(content)
    if not text:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    chunks_text = chunk_text(text)
    embeddings = embedding_model.encode(chunks_text)

    chunks = [
        {"text": t, "embedding": embedding.astype(float).tolist()}
        for t, embedding in zip(chunks_text, embeddings)
    ]

    document = Document(user_id=current_user["user_id"], type=type, filename=file.filename, chunks=chunks)
    doc_dict = document.model_dump()
    doc_dict["uploaded_at"] = doc_dict["uploaded_at"].isoformat()

    await db.documents.insert_one(doc_dict)

    return {"message": "Uploaded successfully", "id": document.id, "type": type, "filename": file.filename}


@api_router.get("/documents/list", response_model=List[DocumentResponse])
async def list_documents(current_user: dict = Depends(get_current_user)):
    docs = await db.documents.find({"user_id": current_user["user_id"]}, {"_id": 0, "chunks": 0}).to_list(100)
    for doc in docs:
        doc["uploaded_at"] = datetime.fromisoformat(doc["uploaded_at"])
    return docs


@api_router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str, current_user: dict = Depends(get_current_user)):
    res = await db.documents.delete_one({"id": doc_id, "user_id": current_user["user_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": "Deleted successfully"}


# --------------------------------------------------------------------------
# Chat Routes (Gemini 2.5 integration)
# --------------------------------------------------------------------------
@api_router.post("/chat/start", response_model=ChatStartResponse)
async def start_chat(request: Request, current_user: dict = Depends(get_current_user)):
    resume = await db.documents.find_one({"user_id": current_user["user_id"], "type": "resume"})
    jd = await db.documents.find_one({"user_id": current_user["user_id"], "type": "jd"})

    if not resume or not jd:
        raise HTTPException(status_code=400, detail="Both resume and job description required")

    jd_text = " ".join([chunk["text"] for chunk in jd.get("chunks", [])[:3]])
    header_google_key = request.headers.get("GOOGLE_API_KEY")
    model_name = request.headers.get("GEMINI_MODEL", llm.DEFAULT_MODEL)  # optional override

    try:
        questions_text = llm.generate_questions(jd_text, api_key=header_google_key, model=model_name)
        questions = [q.strip().lstrip("0123456789.)- ").strip() for q in str(questions_text).split("\n") if q.strip()]
        questions = [q for q in questions if len(q) > 10][:3]
    except Exception as e:
        logger.error(f"Error generating questions: {e}")
        questions = [
            "Can you tell me about your relevant experience?",
            "What are your key strengths for this role?",
            "Why are you interested in this position?",
        ]

    await db.chats.delete_many({"user_id": current_user["user_id"]})
    chat = Chat(user_id=current_user["user_id"], messages=[{"role": "assistant", "content": q} for q in questions])
    chat_dict = chat.model_dump()
    chat_dict["created_at"] = chat_dict["created_at"].isoformat()
    await db.chats.insert_one(chat_dict)

    return ChatStartResponse(questions=questions)


@api_router.post("/chat/query", response_model=ChatQueryResponse)
async def chat_query(request: Request, request_body: ChatQueryRequest, current_user: dict = Depends(get_current_user)):
    try:
        resume = await db.documents.find_one({"user_id": current_user["user_id"], "type": "resume"})
        jd = await db.documents.find_one({"user_id": current_user["user_id"], "type": "jd"})
        if not resume or not jd:
            raise HTTPException(status_code=400, detail="Both documents required")

        chat = await db.chats.find_one({"user_id": current_user["user_id"]})
        if not chat:
            raise HTTPException(status_code=400, detail="Chat not started")

        last_question = chat["messages"][-1]["content"] if chat["messages"] else "Tell me about yourself"

        query_embedding = embedding_model.encode([request_body.message])[0]
        all_chunks = resume.get("chunks", []) + jd.get("chunks", [])
        if not all_chunks:
            raise HTTPException(status_code=400, detail="No content in uploaded documents")

        chunk_embeddings = [c["embedding"] for c in all_chunks if "embedding" in c and c["embedding"]]
        if not chunk_embeddings:
            raise HTTPException(status_code=400, detail="No embeddings found in documents")

        chunk_embeddings = np.array(chunk_embeddings)
        similarities = cosine_similarity([query_embedding], chunk_embeddings)[0]
        max_sim = float(np.max(similarities))
        RELATEDNESS_THRESHOLD = float(os.getenv("RELATEDNESS_THRESHOLD", 0.15))

        if max_sim < RELATEDNESS_THRESHOLD:
            return ChatQueryResponse(
                response="I can only help with questions related to your resume or job description.",
                score=None,
                citations=[],
            )

        top_indices = np.argsort(similarities)[-2:][::-1]
        relevant_chunks = [all_chunks[i]["text"] for i in top_indices]
        citations = [f"Chunk {i+1}" for i in top_indices]
        context = "\n\n".join(relevant_chunks)

        api_key = request.headers.get("GOOGLE_API_KEY")
        model_name = request.headers.get("GEMINI_MODEL", llm.DEFAULT_MODEL)

        feedback_text = llm.evaluate_answer(
            last_question, request_body.message, context, api_key=api_key, model=model_name
        )

        score = 7
        if "Score:" in str(feedback_text):
            try:
                s = str(feedback_text).split("Score:")[1].split("\n")[0]
                score = int("".join(filter(str.isdigit, s)))
                score = min(10, max(1, score))
            except Exception:
                pass

        return ChatQueryResponse(response=str(feedback_text), score=score, citations=citations)

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in chat query:\n" + traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Chat query error: {str(e)}")


# --------------------------------------------------------------------------
# Misc routes
# --------------------------------------------------------------------------
@api_router.get("/")
async def root():
    return {"message": "AI Interview Prep API (Gemini 2.5 Flash)"}


# --------------------------------------------------------------------------
# Include router & CORS
# --------------------------------------------------------------------------
app.include_router(api_router)
cors_env = os.getenv("CORS_ORIGINS", "http://localhost:3000")
origins = [o.strip() for o in cors_env.split(",")]
allow_credentials = not (len(origins) == 1 and origins[0] == "*")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------------------------------
# Run with uvicorn
# --------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
