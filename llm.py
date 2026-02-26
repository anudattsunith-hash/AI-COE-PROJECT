import os
import requests
from utils import load_env

load_env(os.path.join(os.path.dirname(__file__), ".env"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "models/gemini-2.5-flash")


def _sdk_generate(prompt: str):
    try:
        import google.generativeai as genai
    except Exception:
        return None, "sdk-missing"

    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel(GEMINI_MODEL)
        resp = model.generate_content(prompt)
    except Exception as e:
        # surface quota-like errors and generic SDK errors
        msg = str(e)
        if hasattr(e, 'args') and e.args:
            msg = e.args[0]
        return None, msg

    # extract common text representations
    text = getattr(resp, "text", None)
    if text:
        return {"text": text}, None

    candidates = getattr(resp, "candidates", None)
    if candidates and len(candidates) > 0:
        c0 = candidates[0]
        # try common nested shapes
        if hasattr(c0, "content") and hasattr(c0.content, "parts"):
            parts = c0.content.parts
            combined = "".join(getattr(p, "text", "") for p in parts if getattr(p, "text", None))
            if combined:
                return {"text": combined}, None
        # fallback
        return {"text": str(c0)}, None

    return {"raw": str(resp)}, None


def _rest_generate(prompt: str):
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})

    url = f"https://generativelanguage.googleapis.com/v1/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    # Correct REST API format for Gemini
    body = {
        "contents": [{
            "parts": [{
                "text": prompt
            }]
        }]
    }

    try:
        resp = session.post(url, json=body, timeout=30)
    except Exception as e:
        return {"error": True, "exception": str(e), "url": url}

    if 200 <= resp.status_code < 300:
        try:
            return resp.json()
        except Exception:
            return {"ok": True, "raw_text": resp.text}

    # detect quota errors in REST responses
    try:
        j = resp.json()
        err_msg = j.get("error") or j
    except Exception:
        err_msg = resp.text
    return {"error": True, "status_code": resp.status_code, "body": err_msg}


def generate_text(prompt: str, temperature: float = 0.0, max_output_tokens: int = 512):
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not set in environment")

    # 1) Try SDK path
    sdk_res, sdk_err = _sdk_generate(prompt)
    if sdk_res is not None:
        if sdk_err is None:
            return sdk_res
        # SDK returned an error string (e.g., quota) — normalize
        return {"error": True, "source": "sdk", "message": sdk_err}

    # If SDK not available, fall back to REST
    rest = _rest_generate(prompt)
    return rest
