# AI Interview Prep

A small web app that helps practice interview answers by comparing a candidate's resume to a job description and generating/scoring responses.

This repository contains two main parts:

- `backend/` — FastAPI service that handles authentication, document upload, embeddings, and chat/evaluation logic.
- `frontend/` — React app (Create React App with `craco`) that provides the UI.

This README focuses on getting the project running locally (Windows PowerShell examples). macOS/Linux usage is similar — replace PowerShell commands with your shell equivalents.

Contents:
- Quick start (backend & frontend)
- Developer diagnostics (dev-only endpoints and key-check)
- Troubleshooting and common fixes
- Notes on behavior and security

---

## Quick start (Windows PowerShell)

Clone the repository and open a PowerShell terminal:

```powershell
git clone <repo-url>
cd <repo-folder>
```

### Prerequisites

- Python 3.11 (recommended) and venv
- Node.js 18.x (LTS recommended). The frontend has known issues on Node 20+ with some dev tooling — use Node 18 if you hit build/runtime errors.
- Yarn (v1 or v2 works)
- MongoDB (local or Atlas) — set `MONGO_URL` accordingly

### Backend — setup and run

1. Switch to the backend folder:

```powershell
cd backend
```

2. Create and activate a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Notes:
- Heavy ML packages (torch, sentence-transformers) are large. If `pip` fails for those, consider installing `pytorch` via Conda first, or use platform-specific wheels.

3. Create a `.env` in `backend/` (copy the example or create new). Minimal example for Google provider:

```text
MONGO_URL=mongodb://localhost:27017
DB_NAME=interview_db
GOOGLE_API_KEY=YOUR_GOOGLE_API_KEY_HERE
LLM_PROVIDER=google
JWT_SECRET=change-me-for-prod
CORS_ORIGINS=http://localhost:3000
```

If you prefer OpenAI, set `OPENAI_API_KEY` and `LLM_PROVIDER=openai`.

Security note: Do not commit real API keys to source control. `.env` is for local development only.

4. Start the backend (development mode):

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

5. Verify the backend is up:

```powershell
# health
Invoke-RestMethod -Uri http://localhost:8000/api/
# openapi (shows registered routes)
Invoke-WebRequest -Uri http://localhost:8000/openapi.json
```

### Frontend — setup and run

1. Open a new PowerShell window and go to the frontend folder:

```powershell
cd frontend
```

2. Configure the backend URL for the front-end dev server (session-only):

```powershell
# $env:REACT_APP_BACKEND_URL = 'http://localhost:8000'
```

Or create `frontend/.env.local` with:

```texthttps://meet.google.com/ukf-cxfk-puq
REACT_APP_BACKEND_URL=http://localhost:8000
```

3. Install and start the frontend:

```powershell
yarn install
yarn start
```

4. Developer "Set API Key" flow (local dev convenience):

- Open the app in the browser at `http://localhost:3000`.
- Navigate to Chat → "Set API Key". Choose provider (`google` or `openai`) and paste your key.
- The key is stored locally in `localStorage` under `ai_key` and `ai_provider` and is used only for local development requests.

Again: this frontend key flow is for local testing only — it stores the key in the browser. For production, put the key in `backend/.env` and let the server handle requests.

---

## Developer diagnostics (dev-only)

I added a small dev-only endpoint to help validate Google API keys and inspect Google responses. This endpoint is intended for local debugging only and should not be exposed in production.

- POST `http://localhost:8000/api/llm/key_check`
- Header: `x-dev-key-check: true`
- Body: `{ "api_key": "<key>", "model": "text-bison-001" }`

PowerShell example:

```powershell
$body = @{ api_key = 'YOUR_GOOGLE_KEY'; model = 'text-bison-001' } | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:8000/api/llm/key_check -Method Post -Headers @{ 'x-dev-key-check' = 'true' } -ContentType 'application/json' -Body $body
```

If this endpoint returns 404/Not Found:
- Ensure you're running the backend process that contains the latest code (stop any old uvicorn processes and start it again in the foreground so you can see logs).
- Check `http://localhost:8000/openapi.json` to confirm the `llm/key_check` path is registered.

If Google returns 401/403/404 in the response body, follow the response hints:
- 401/403: check your API key and project permissions.
- 404 (model not found): you may not have access to the requested model; enable the Generative Language API and ensure your project has billing enabled and proper IAM.

---

## Integration checks (quick)

- Backend root: GET `http://localhost:8000/api/` should return a JSON message.
- OpenAPI: `http://localhost:8000/openapi.json` shows registered endpoints (chat, documents, auth).
- From the frontend, the Chat page will call `/api/chat/start` on load — if CORS or key issues exist you will see errors in the browser console/network tab.

If you see HTML 404 responses from Google or `500` from `/api/chat/query`, use the dev key-check endpoint to see Google’s raw JSON response and follow the guidance (enable API, set billing, remove restrictive key restrictions while testing).

---

## Troubleshooting

- CORS: the backend is configured to allow `http://localhost:3000` by default. If your frontend runs on a different origin, add it to `CORS_ORIGINS` in `backend/.env` and restart the server. Also ensure credentials usage matches your front-end fetch/axios config.
- Node/AJV errors: if `yarn start` fails with AJV/schema-utils/terser errors, try installing Node 18.x (LTS). Remove `node_modules` and run `yarn install` again. If problems persist, share the frontend console logs and package manager output and I can suggest dependency pins.
- Google API errors: common failures are 401/403 (invalid/unauthorized key) or 404 "Model not found" (access to model not enabled for your project). The dev `llm/key_check` endpoint will surface Google’s response for faster debugging.
- Backend 500s: check the running backend logs (the terminal running uvicorn) for tracebacks. Run uvicorn in the foreground so traces print to your console if you aren't already.

Short checklist when debugging:
1. Confirm backend process is the edited code (stop old processes; start with `python -m uvicorn server:app --reload --host 0.0.0.0 --port 8000` and watch logs).
2. Confirm `openapi.json` contains `llm/key_check` if you expect to use it.
3. Use the dev key-check endpoint to inspect Google responses.
4. If model access issues persist, check Google Cloud Console for API enablement, billing, and key restrictions.

---

## Behavior notes

- The backend computes embeddings for uploaded documents and attempts to answer only from that context. When a user question is clearly out-of-scope (low embedding similarity), the backend returns a polite refusal message rather than inventing facts.
- The LLM provider is configurable via `LLM_PROVIDER` and the backend supports per-request API key overrides via headers (`x-google-api-key` or `x-openai-api-key`) for local testing convenience. Do not rely on per-request keys in production.

---

## Next steps / optional improvements

If you'd like, I can:

- Add a `docker-compose.yml` to run Mongo + backend + frontend together for easier local setup.
- Add a small PowerShell script to create `.venv`, install dependencies, and start backend/frontend for Windows developers.
- Pin frontend dependency resolutions to avoid AJV/startup errors on certain Node versions.
- Replace the dev key-check endpoint with a secure admin-only route (or remove it entirely for production).

Tell me which of the above you'd like and I'll implement it.

---

## Contact

For questions or help running the project, open an issue in the repository with logs and a description of the problem.



