from __future__ import annotations

import hashlib
import logging
from typing import Final, Dict, Any

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, validator

# --- Use relative imports ---
from . import custom_DES
from .config import BASE_DIR, Settings, get_settings
# --- End ---


# --- Logging Setup ---
logs_dir = BASE_DIR / "logs"
logs_dir.mkdir(exist_ok=True)
logger = logging.getLogger("oracle")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.FileHandler(logs_dir / "requests.log")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s: %(message)s"))
    logger.addHandler(handler)
    print("Logger configured.")
else:
     print("Logger already configured.")

# --- FastAPI App ---
app = FastAPI(title="4-Round DES Web Oracle (with API)", version="0.3.0", docs_url=None, redoc_url=None)
settings: Settings | None = None
PLAINTEXT_LEN: Final[int] = 16

# --- Pydantic Model ---
class EncryptRequest(BaseModel):
    plaintext: str = Field(..., min_length=PLAINTEXT_LEN, max_length=PLAINTEXT_LEN)
    @validator('plaintext')
    def plaintext_must_be_hex(cls, v):
        v = v.strip().upper()
        if len(v) != PLAINTEXT_LEN:
            raise ValueError(f'Plaintext must be exactly {PLAINTEXT_LEN} hex characters')
        if not all(c in '0123456789ABCDEF' for c in v):
            raise ValueError('Plaintext must contain only hexadecimal characters (0-9, A-F)')
        return v

# --- HTML Form Rendering ---
def render_form(message: str = "", plaintext: str = "") -> HTMLResponse:
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8" />
        <title>4-Round DES Oracle</title>
        <style>
            body {{ font-family: Arial, sans-serif; max-width: 520px; margin: 4rem auto; }}
            form {{ display: flex; flex-direction: column; gap: 0.75rem; }}
            label {{ font-weight: bold; }}
            input[type="text"] {{ padding: 0.6rem; font-family: monospace; font-size: 1rem; }}
            button {{ padding: 0.65rem; font-weight: bold; }}
            .message {{ margin-top: 1rem; padding: 0.8rem; border-left: 4px solid #ccc; background: #f5f5f5; }}
            .error {{ border-color: #c62828; background: #ffebee; }}
            .cipher {{ border-color: #2e7d32; background: #e8f5e9; }}
        </style>
    </head>
    <body>
        <h1>4-Round DES Oracle</h1>
        
        <!-- *** THE FIX *** -->
        <!-- action="" tells the browser to POST to the CURRENT URL -->
        <form method="post" action="" novalidate>
        <!-- *************** -->
        
            <label for="plaintext">Plaintext (16 hexadecimal characters)</label>
            <input type="text" id="plaintext" name="plaintext" value="{plaintext}" maxlength="{PLAINTEXT_LEN}" required />
            <button type="submit">Encrypt (Web Form)</button>
        </form>
        {message}
        <hr style="margin-top: 2rem; margin-bottom: 1rem;">
        <p style="font-size: 0.9rem; color: #555;">Alternatively, use the API endpoint at <code>/api/encrypt</code> (POST JSON: <code>{{"plaintext": "HEXSTRING"}}</code>).</p>
    </body>
    </html>
    """
    return HTMLResponse(html)

# --- Startup Event ---
@app.on_event("startup")
def startup() -> None:
    global settings
    try:
        settings = get_settings()
        print(f"Oracle started. Key loaded from environment.")
    except RuntimeError as e:
        print(f"FATAL: Configuration error: {e}")
        settings = None

# --- Web Form Routes ---
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def show_form() -> HTMLResponse:
    return render_form()

@app.post("/", response_class=HTMLResponse, include_in_schema=False)
def handle_form(plaintext: str = Form(...)) -> HTMLResponse:
    if settings is None:
         return render_form(message='<div class="message error">Oracle configuration failed.</div>')
    user_input = plaintext.strip()
    pt_clean = user_input.upper()
    if not pt_clean: message = '<div class="message error">Plaintext is required.</div>'
    elif len(pt_clean) != PLAINTEXT_LEN: message = f'<div class="message error">Plaintext must be exactly {PLAINTEXT_LEN} hexadecimal characters.</div>'
    elif any(ch not in "0123456789ABCDEF" for ch in pt_clean): message = '<div class="message error">Plaintext contains non-hex characters (allowed: 0-9, A-F).</div>'
    else:
        try:
            ciphertext = custom_DES.des_encrypt_hex(pt_clean, settings.oracle_key)
            message = f'<div class="message cipher"><strong>Ciphertext:</strong> {ciphertext}</div>'
            return render_form(message=message, plaintext="")
        except Exception:
            message = '<div class="message error">Encryption failed. Please try again later.</div>'
    return render_form(message=message, plaintext=pt_clean)

# --- JSON API Endpoint ---
@app.post("/api/encrypt", response_model=Dict[str, str])
async def api_encrypt(request_data: EncryptRequest) -> Dict[str, str]:
    if settings is None:
        raise HTTPException(status_code=503, detail="Oracle service unavailable due to configuration error.")
    plaintext_hex = request_data.plaintext
    try:
        ciphertext = custom_DES.des_encrypt_hex(plaintext_hex, settings.oracle_key)
        return {"ciphertext": ciphertext}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error during encryption.")
