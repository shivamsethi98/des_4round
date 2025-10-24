from __future__ import annotations

import hashlib
import logging
from typing import Final, Dict, Any

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field, validator

# --- Import modules from the same package ---
try:
    from . import custom_DES
    from .config import BASE_DIR, Settings, get_settings
except ImportError:
    # Fallback for running directly (not as a module)
    import sys
    from pathlib import Path
    # Add the oracle_app directory to the path
    sys.path.insert(0, str(Path(__file__).parent))
    import custom_DES
    from config import BASE_DIR, Settings, get_settings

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
# Disabled docs for security/simplicity in assignment context
app = FastAPI(title="4-Round DES Web Oracle (with API)", version="0.3.1", docs_url=None, redoc_url=None)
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

# --- HTML Form Rendering (Updated Title/Intro Text) ---
def render_form(message: str = "", plaintext: str = "") -> HTMLResponse:
    # Simple message added - customize as needed
    intro_message = "<p>Enter plaintext to encrypt using the 4-Round Custom DES Oracle.</p>"
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8" />
        <title>Assignment DES Oracle</title>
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
        <h1>Assignment Oracle: 4-Round Custom DES</h1>
        {intro_message}
        
        {message}

        <form method="post" action="" novalidate style="margin-top: 1rem;">
            <label for="plaintext">Plaintext (16 hexadecimal characters)</label>
            <input type="text" id="plaintext" name="plaintext" value="{plaintext}" maxlength="{PLAINTEXT_LEN}" required />
            <button type="submit">Encrypt</button>
        </form>
        
        <hr style="margin-top: 2rem; margin-bottom: 1rem;">
        <p style="font-size: 0.9rem; color: #555;">For automated analysis, use the API endpoint at <code>/api/encrypt</code> (POST JSON: <code>{{"plaintext": "HEXSTRING"}}</code>).</p>
    </body>
    </html>
    """
    return HTMLResponse(html)

def render_landing_page(message: str = "", roll_number: str = "") -> HTMLResponse:
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8" />
        <title>DES Oracle - Student Login</title>
        <style>
            body {{ font-family: Arial, sans-serif; max-width: 520px; margin: 4rem auto; }}
            form {{ display: flex; flex-direction: column; gap: 0.75rem; }}
            label {{ font-weight: bold; }}
            input[type="text"] {{ padding: 0.6rem; font-family: monospace; font-size: 1rem; }}
            button {{ padding: 0.65rem; font-weight: bold; background: #1976d2; color: white; border: none; cursor: pointer; }}
            button:hover {{ background: #1565c0; }}
            .message {{ margin-top: 1rem; padding: 0.8rem; border-left: 4px solid #ccc; background: #f5f5f5; }}
            .error {{ border-color: #c62828; background: #ffebee; }}
            .info {{ margin-bottom: 1.5rem; padding: 1rem; background: #e3f2fd; border-left: 4px solid #1976d2; }}
        </style>
    </head>
    <body>
        <h1>4-Round DES Oracle</h1>
        
        <div class="info">
            <p><strong>Welcome to the DES Oracle Assignment</strong></p>
            <p>Enter your roll number to access your personalized oracle.</p>
        </div>
        
        {message}

        <form method="post" action="" novalidate>
            <label for="roll_number">Roll Number</label>
            <input type="text" id="roll_number" name="roll_number" value="{roll_number}" 
                   placeholder="e.g., cs22btech11004" required />
            <button type="submit">Access Oracle</button>
        </form>
        
        <hr style="margin-top: 2rem; margin-bottom: 1rem;">
        <p style="font-size: 0.85rem; color: #666;">
            <strong>Note:</strong> Each student has a unique oracle with a different encryption key.
            Make sure to use your assigned roll number.
        </p>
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
        logger.info(f"Oracle started with key ending in ...{settings.oracle_key[-4:]}")
        print(f"Oracle started. Key loaded from environment.")
        # Optionally print full key for debugging/verification if needed
        # print(f"DEBUG ONLY - Full Key: {settings.oracle_key}")
    except RuntimeError as e:
        logger.error(f"FATAL: Configuration error on startup: {e}")
        print(f"FATAL: Configuration error: {e}")
        settings = None

# --- Web Form Routes ---
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def show_form() -> HTMLResponse:
    # If no settings loaded, show landing page for roll number entry
    if settings is None:
        return render_landing_page()
    # Otherwise show the oracle form
    return render_form()

@app.post("/", include_in_schema=False)
def handle_form(request: Request, plaintext: str = Form(None), roll_number: str = Form(None)):
    # Landing page mode: redirect to roll number path
    if settings is None:
        if not roll_number:
            return render_landing_page(message='<div class="message error">Please enter your roll number.</div>')
        
        # Clean and validate roll number format
        roll_clean = roll_number.strip().lower()
        if not roll_clean or not all(c.isalnum() for c in roll_clean):
            return render_landing_page(
                message='<div class="message error">Invalid roll number format. Use only letters and numbers.</div>',
                roll_number=roll_number
            )
        
        # Redirect to the student's oracle
        return RedirectResponse(url=f"/{roll_clean}", status_code=303)
    
    # Oracle mode: handle encryption
    if not plaintext:
        return render_form(message='<div class="message error">Plaintext is required.</div>')
    
    user_input = plaintext.strip()
    pt_clean = user_input.upper()
    error_message = None

    if not pt_clean:
        error_message = '<div class="message error">Plaintext is required.</div>'
    elif len(pt_clean) != PLAINTEXT_LEN:
        error_message = f'<div class="message error">Plaintext must be exactly {PLAINTEXT_LEN} hexadecimal characters.</div>'
    elif any(ch not in "0123456789ABCDEF" for ch in pt_clean):
        error_message = '<div class="message error">Plaintext contains non-hex characters (allowed: 0-9, A-F).</div>'

    if error_message:
        return render_form(message=error_message, plaintext=pt_clean)
    
    try:
        ciphertext = custom_DES.des_encrypt_hex(pt_clean, settings.oracle_key)
        pt_hash = hashlib.sha256(bytes.fromhex(pt_clean)).hexdigest()[:10]
        logger.info(f"FORM Request - PT Hash: {pt_hash}, CT: {ciphertext}")
        success_message = f'<div class="message cipher"><strong>Ciphertext:</strong> {ciphertext}</div>'
        return render_form(message=success_message, plaintext="")
    except Exception as e:
        logger.exception(f"FORM Encryption failed for input {pt_clean}")
        encryption_error_message = '<div class="message error">Encryption failed due to an internal error.</div>'
        return render_form(message=encryption_error_message, plaintext=pt_clean)

# --- JSON API Endpoint ---
@app.post("/api/encrypt", response_model=Dict[str, str])
async def api_encrypt(request_data: EncryptRequest) -> Dict[str, str]:
    if settings is None:
        logger.error("API request received but oracle settings not loaded.")
        raise HTTPException(status_code=503, detail="Oracle service unavailable due to configuration error.")

    plaintext_hex = request_data.plaintext # Already validated by Pydantic

    try:
        ciphertext = custom_DES.des_encrypt_hex(plaintext_hex, settings.oracle_key)
        # Log API request
        pt_hash = hashlib.sha256(bytes.fromhex(plaintext_hex)).hexdigest()[:10]
        logger.info(f"API Request - PT Hash: {pt_hash}, CT: {ciphertext}")
        return {"ciphertext": ciphertext}
    except ValueError as ve:
        logger.warning(f"API Bad Input (post-validation?): {plaintext_hex} - Error: {ve}")
        raise HTTPException(status_code=400, detail=f"Invalid input format: {ve}")
    except Exception as e:
        logger.exception(f"API Encryption failed for input {plaintext_hex}")
        raise HTTPException(status_code=500, detail="Internal server error during encryption.")

