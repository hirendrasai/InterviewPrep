import os
import requests
import logging

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------
GOOGLE_API_KEY = os.environ.get('GOOGLE_API_KEY', '')
DEFAULT_MODEL = 'models/gemini-2.5-flash'   # upgraded from gemini-pro

# ---------------------------------------------------------------------
# Core API call
# ---------------------------------------------------------------------
def _call_google_generate(
    prompt_text: str,
    model: str = DEFAULT_MODEL,
    max_output_tokens: int = 512,
    temperature: float = 0.2,
    api_key: str | None = None,
):
    """
    Calls the Google Generative Language API (Gemini 2.5 Flash).
    """
    key = api_key or GOOGLE_API_KEY
    if not key:
        raise RuntimeError("Google API key not configured")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    body = {
        "contents": [
            {"parts": [{"text": prompt_text}]}
        ],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
        },
    }

    logger.debug("Calling Gemini API: %s", url)
    r = requests.post(url, json=body, timeout=40)
    logger.debug("Gemini response status=%s", r.status_code)

    if r.status_code != 200:
        logger.error("Gemini API failed: %s %s", r.status_code, r.text)
        raise RuntimeError(f"Google API error: {r.status_code} {r.text}")

    try:
        data = r.json()
    except ValueError:
        return r.text

    # New Gemini format: data['candidates'][0]['content']['parts'][0]['text']
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        # Backwards compatibility fallbacks
        if "candidates" in data and len(data["candidates"]) > 0:
            cand = data["candidates"][0]
            if isinstance(cand, dict):
                if "output" in cand:
                    return cand["output"]
                if "content" in cand:
                    if isinstance(cand["content"], dict):
                        parts = cand["content"].get("parts", [])
                        if parts and isinstance(parts[0], dict):
                            return parts[0].get("text", "")
                    elif isinstance(cand["content"], str):
                        return cand["content"]
        return str(data)

# ---------------------------------------------------------------------
# Diagnostics
# ---------------------------------------------------------------------
def test_google_key(api_key: str, model: str = DEFAULT_MODEL) -> dict:
    """Test a Google API key by calling the generate endpoint."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = {
        "contents": [{"parts": [{"text": "Test prompt: say 'ok'"}]}],
        "generationConfig": {"maxOutputTokens": 16},
    }
    try:
        r = requests.post(url, json=body, timeout=15)
    except Exception as e:
        logger.exception("Error testing Google key")
        return {"status_code": 0, "text": str(e), "json": None}

    result = {"status_code": r.status_code, "text": r.text}
    try:
        result["json"] = r.json()
    except ValueError:
        result["json"] = None
    return result

# ---------------------------------------------------------------------
# Business logic functions
# ---------------------------------------------------------------------
def generate_questions(jd_text, **kwargs):
    prompt = f"""Generate 3 clear interview questions based on this job description:

{jd_text}

Each question should be on a new line."""
    return _call_google_generate(prompt, **kwargs)


def evaluate_answer(question, answer, context, **kwargs):
    prompt = f"""Evaluate this interview response.

Only use the provided context. If the answer or question are unrelated, reply exactly:
"I can only help with interview practice related to the uploaded resume and job description."

Question: {question}
Answer: {answer}

Relevant context:
{context}

Provide:
1. A score from 1–10
2. Constructive feedback (max 100 words)

Format:
Score: X/10
Feedback: ..."""
    return _call_google_generate(prompt, **kwargs)
