from __future__ import annotations

import hashlib
import logging
from typing import Final, Dict, Any

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, validator # For request body validation

import custom_DES # Assumes custom_DES.py is in the same directory or accessible
# Assuming config.py is in a subdirectory 'app' or similar, adjust import if needed
# If main.py and config.py are siblings, use: from config import ...
try:
    # Adjust this import based on your actual project structure
    from .config import BASE_DIR, Settings, get_settings 
except ImportError:
    # Fallback if running as a simple script (main.py, config.py, custom_DES.py in same dir)
    print("Attempting fallback import for config...")
    from config import BASE_DIR, Settings, get_settings


# --- Logging Setup ---
logs_dir = BASE_DIR / "logs"
logs_dir.mkdir(exist_ok=True) # Create logs dir if it doesn't exist

logger = logging.getLogger("oracle")
logger.setLevel(logging.INFO)
# Prevent adding handler multiple times if script reloads (e.g., with uvicorn --reload)
if not logger.handlers:
    handler = logging.FileHandler(logs_dir / "requests.log")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s: %(message)s"))
    logger.addHandler(handler)
    print("Logger configured.")
else:
     print("Logger already configured.")

# --- FastAPI App ---
app = FastAPI(title="4-Round DES Web Oracle (with API)", version="0.3.0")

settings: Settings | None = None
PLAINTEXT_LEN: Final[int] = 16 # Hex characters (64 bits)

# --- Pydantic Model for API Input Validation ---
class EncryptRequest(BaseModel):
    plaintext: str = Field(..., min_length=PLAINTEXT_LEN, max_length=PLAINTEXT_LEN)

    @validator('plaintext')
    def plaintext_must_be_hex(cls, v):
        v = v.strip().upper()
        if len(v) != PLAINTEXT_LEN:
             # This check is redundant due to min/max_length but good practice
            raise ValueError(f'Plaintext must be exactly {PLAINTEXT_LEN} hex characters')
        if not all(c in '0123456789ABCDEF' for c in v):
            raise ValueError('Plaintext must contain only hexadecimal characters (0-9, A-F)')
        return v

# --- HTML Form Rendering ---
def render_form(message: str = "", plaintext: str = "") -> HTMLResponse:
    # ... (HTML content remains exactly the same as your previous version) ...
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
        <form method="post" action="/" novalidate>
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
        logger.info(f"Oracle started with key ending in ...{settings.oracle_key[-4:]}") # Log only partial key
        print(f"Oracle started. Key loaded from environment.")
        # DO NOT print the full key here in a real deployment
        # For assignment verification, you might print it conditionally based on an env var
        # Or just rely on checking the key file/env var directly.
        # print(f"DEBUG ONLY - Full Key: {settings.oracle_key}")
    except RuntimeError as e:
        logger.error(f"FATAL: Configuration error on startup: {e}")
        print(f"FATAL: Configuration error: {e}")
        # Optionally exit or prevent app from fully starting
        settings = None # Ensure settings is None if load failed

# --- Web Form Routes (Keep for manual testing) ---
@app.get("/", response_class=HTMLResponse, include_in_schema=False) # Hide from API docs
def show_form() -> HTMLResponse:
    return render_form()

@app.post("/", response_class=HTMLResponse, include_in_schema=False) # Hide from API docs
def handle_form(plaintext: str = Form(...)) -> HTMLResponse:
    if settings is None:
         # Handle case where startup failed
         return render_form(message='<div class="message error">Oracle configuration failed.</div>')

    user_input = plaintext.strip()
    pt_clean = user_input.upper()

    # Basic validation duplicated here for the form route
    if not pt_clean: message = '<div class="message error">Plaintext is required.</div>'
    elif len(pt_clean) != PLAINTEXT_LEN: message = f'<div class="message error">Plaintext must be exactly {PLAINTEXT_LEN} hexadecimal characters.</div>'
    elif any(ch not in "0123456789ABCDEF" for ch in pt_clean): message = '<div class="message error">Plaintext contains non-hex characters (allowed: 0-9, A-F).</div>'
    else:
        try:
            ciphertext = custom_DES.des_encrypt_hex(pt_clean, settings.oracle_key)
            # Log request (hashed PT for privacy if needed, CT is fine)
            pt_hash = hashlib.sha256(bytes.fromhex(pt_clean)).hexdigest()[:10] # Short hash
            logger.info(f"FORM Request - PT Hash: {pt_hash}, CT: {ciphertext}")
            message = f'<div class="message cipher"><strong>Ciphertext:</strong> {ciphertext}</div>'
            return render_form(message=message, plaintext="") # Clear input on success
        except Exception:
            logger.exception("Encryption failed via form for input %s", pt_clean)
            message = '<div class="message error">Encryption failed. Please try again later.</div>'

    return render_form(message=message, plaintext=pt_clean) # Keep input on error

# --- JSON API Endpoint ---
@app.post("/api/encrypt", response_model=Dict[str, str])
async def api_encrypt(request_data: EncryptRequest) -> Dict[str, str]:
    """
    Encrypts the provided 16-character hexadecimal plaintext using 4-round custom DES.
    Input: JSON body {"plaintext": "HEXSTRING"}
    Output: JSON body {"ciphertext": "HEXSTRING"} or {"error": "DESCRIPTION"}
    """
    if settings is None:
        logger.error("API request received but oracle settings not loaded.")
        raise HTTPException(status_code=503, detail="Oracle service unavailable due to configuration error.")

    plaintext_hex = request_data.plaintext # Already validated by Pydantic

    try:
        ciphertext = custom_DES.des_encrypt_hex(plaintext_hex, settings.oracle_key)

        # Log request (optional: consider hashing PT if sensitive)
        pt_hash = hashlib.sha256(bytes.fromhex(plaintext_hex)).hexdigest()[:10] # Short hash
        logger.info(f"API Request - PT Hash: {pt_hash}, CT: {ciphertext}")

        return {"ciphertext": ciphertext}

    except ValueError as ve: # Should be caught by Pydantic, but just in case
        logger.warning(f"API Bad Input (post-validation?): {plaintext_hex} - Error: {ve}")
        raise HTTPException(status_code=400, detail=f"Invalid input: {ve}")
    except Exception as e:
        logger.exception("API Encryption failed for input %s", plaintext_hex)
        raise HTTPException(status_code=500, detail="Internal server error during encryption.")

# --- Root path redirect or info (Optional) ---
# You might want GET /api to return some info instead of 404
# @app.get("/api")
# def api_info():
#     return {"message": "DES Oracle API. Use POST /api/encrypt"}

# --- Running the App (If running directly, e.g., python main.py) ---
# Note: For production/deployment, use uvicorn command line:
# uvicorn main:app --host 0.0.0.0 --port 8000
if __name__ == "__main__":
    import uvicorn
    # Check if settings loaded correctly before starting
    if settings is None:
         print("Cannot start server: Oracle settings failed to load. Check .env file or environment variables.")
    else:
        # Port for local testing
        uvicorn.run(app, host="127.0.0.1", port=5001)
