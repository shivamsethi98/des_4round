from __future__ import annotations

import hashlib
import logging
import os
import json
from typing import Final, Dict, Any, Optional

from fastapi import FastAPI, Form, HTTPException, Request, Header
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field, validator
import redis
import jwt
import requests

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

# --- Redis Configuration ---
REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
RATE_LIMIT_PER_DAY = 256
RATE_LIMIT_WINDOW = 86400  # 24 hours in seconds

# --- Cloudflare Access Configuration ---
CF_TEAM_DOMAIN = os.environ.get("CF_TEAM_DOMAIN", "https://bombay-kettle.cloudflareaccess.com")
CF_CERTS_URL = f"{CF_TEAM_DOMAIN}/cdn-cgi/access/certs"

# Initialize Redis client
redis_client: Optional[redis.Redis] = None

# Cache for CF public keys
cf_public_keys: Optional[list] = None
cf_keys_last_fetch: float = 0
CF_KEYS_CACHE_TTL = 3600  # Cache keys for 1 hour

def get_redis_client() -> Optional[redis.Redis]:
    """Get or create Redis client."""
    global redis_client
    if redis_client is None:
        try:
            redis_client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2
            )
            # Test connection
            redis_client.ping()
            logger.info(f"Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            redis_client = None
    return redis_client


def get_cf_public_keys() -> list:
    """
    Get Cloudflare Access public keys for JWT verification.
    Caches keys for CF_KEYS_CACHE_TTL seconds.
    """
    global cf_public_keys, cf_keys_last_fetch
    import time
    
    current_time = time.time()
    
    # Return cached keys if still valid
    if cf_public_keys and (current_time - cf_keys_last_fetch) < CF_KEYS_CACHE_TTL:
        return cf_public_keys
    
    try:
        response = requests.get(CF_CERTS_URL, timeout=5)
        response.raise_for_status()
        jwk_set = response.json()
        
        public_keys = []
        for key_dict in jwk_set.get('keys', []):
            try:
                public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key_dict))
                public_keys.append(public_key)
            except Exception as e:
                logger.error(f"Failed to parse JWK: {e}")
                continue
        
        if public_keys:
            cf_public_keys = public_keys
            cf_keys_last_fetch = current_time
            logger.info(f"Fetched {len(public_keys)} CF public keys")
        
        return public_keys
        
    except Exception as e:
        logger.error(f"Failed to fetch CF public keys: {e}")
        # Return cached keys if available, even if expired
        return cf_public_keys if cf_public_keys else []


def extract_client_id_from_jwt(token: str) -> Optional[str]:
    """
    Extract the Client ID from Cloudflare Access JWT.
    For service tokens, this is in the 'common_name' field.
    For user tokens, this could be in 'email' or 'sub' field.
    
    Returns the client identifier or None if extraction fails.
    """
    if not token:
        return None
    
    try:
        # First, try to decode without verification to check token structure
        # This is just to extract the client_id, full verification can be added later
        unverified_payload = jwt.decode(token, options={"verify_signature": False})
        
        # For service tokens, use common_name
        if 'common_name' in unverified_payload:
            client_id = unverified_payload['common_name']
            logger.debug(f"Extracted service token client_id: {client_id[:20]}...")
            return client_id
        
        # For user tokens, use email or sub as identifier
        if 'email' in unverified_payload:
            client_id = unverified_payload['email']
            logger.debug(f"Extracted user email: {client_id}")
            return client_id
        
        if 'sub' in unverified_payload:
            client_id = unverified_payload['sub']
            logger.debug(f"Extracted user sub: {client_id[:20]}...")
            return client_id
        
        logger.warning(f"No client identifier found in JWT payload: {list(unverified_payload.keys())}")
        return None
        
    except jwt.DecodeError as e:
        logger.error(f"Failed to decode JWT: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error extracting client ID: {e}")
        return None


def verify_cf_jwt(token: str) -> Optional[dict]:
    """
    Verify Cloudflare Access JWT and return payload.
    Returns None if verification fails.
    """
    if not token:
        return None
    
    keys = get_cf_public_keys()
    if not keys:
        logger.warning("No CF public keys available for JWT verification")
        # For now, proceed without verification (fail open)
        # In production, you might want to fail closed
        try:
            return jwt.decode(token, options={"verify_signature": False})
        except:
            return None
    
    # Try each key until one works (handles key rotation)
    for key in keys:
        try:
            payload = jwt.decode(
                token,
                key=key,
                algorithms=['RS256'],
                options={
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_iat": True,
                }
            )
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("JWT has expired")
            return None
        except jwt.InvalidTokenError:
            # Try next key
            continue
        except Exception as e:
            logger.error(f"JWT verification error: {e}")
            continue
    
    logger.warning("JWT verification failed with all available keys")
    return None


def check_rate_limit(client_id: str) -> tuple[bool, int]:
    """
    Check if client has exceeded rate limit.
    
    Args:
        client_id: Cloudflare Access Client ID
    
    Returns:
        (allowed: bool, remaining: int)
    """
    r = get_redis_client()
    
    if r is None:
        # Redis unavailable - fail open (allow request) or fail closed (deny)?
        # For assignment: fail open (allow) to not block students if Redis is down
        logger.warning(f"Redis unavailable - allowing request for {client_id[:20]}...")
        return True, RATE_LIMIT_PER_DAY
    
    key = f"ratelimit:{client_id}"
    
    try:
        current = r.get(key)
        
        if current is None:
            # First request in this window
            r.setex(key, RATE_LIMIT_WINDOW, 1)
            remaining = RATE_LIMIT_PER_DAY - 1
            logger.info(f"Rate limit initialized for {client_id[:20]}... (1/{RATE_LIMIT_PER_DAY})")
            return True, remaining
        
        count = int(current)
        
        if count >= RATE_LIMIT_PER_DAY:
            # Limit exceeded
            logger.warning(f"Rate limit exceeded for {client_id[:20]}... ({count}/{RATE_LIMIT_PER_DAY})")
            return False, 0
        
        # Increment counter (atomic)
        new_count = r.incr(key)
        remaining = RATE_LIMIT_PER_DAY - new_count
        
        return True, remaining
        
    except redis.RedisError as e:
        logger.error(f"Redis error during rate limit check: {e}")
        # Fail open
        return True, RATE_LIMIT_PER_DAY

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
            <p><strong>Welcome to the 4 round DES Assignment</strong></p>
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
            Make sure to use your roll number.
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

# --- JSON API Endpoint with Rate Limiting ---
@app.post("/api/encrypt", response_model=Dict[str, str])
async def api_encrypt(
    request_data: EncryptRequest,
    cf_access_jwt_assertion: Optional[str] = Header(None, alias="Cf-Access-Jwt-Assertion")
) -> Dict[str, str]:
    if settings is None:
        logger.error("API request received but oracle settings not loaded.")
        raise HTTPException(status_code=503, detail="Oracle service unavailable due to configuration error.")

    # Extract client ID from Cloudflare Access JWT
    client_id = None
    if cf_access_jwt_assertion:
        client_id = extract_client_id_from_jwt(cf_access_jwt_assertion)
        
        if client_id:
            # Rate limiting check
            allowed, remaining = check_rate_limit(client_id)
            
            if not allowed:
                logger.warning(f"Rate limit exceeded for client {client_id[:20]}...")
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded. You have used all {RATE_LIMIT_PER_DAY} queries for today. Try again in 24 hours.",
                    headers={
                        "X-RateLimit-Limit": str(RATE_LIMIT_PER_DAY),
                        "X-RateLimit-Remaining": "0",
                        "Retry-After": "86400"
                    }
                )
        else:
            logger.warning("Could not extract client ID from JWT - allowing request")
            remaining = RATE_LIMIT_PER_DAY
    else:
        # No JWT header (direct access without Cloudflare)
        logger.warning("API request without Cf-Access-Jwt-Assertion header - allowing for compatibility")
        remaining = RATE_LIMIT_PER_DAY

    plaintext_hex = request_data.plaintext # Already validated by Pydantic

    try:
        ciphertext = custom_DES.des_encrypt_hex(plaintext_hex, settings.oracle_key)
        # Log API request with client info
        pt_hash = hashlib.sha256(bytes.fromhex(plaintext_hex)).hexdigest()[:10]
        client_short = client_id[:20] if client_id else "DIRECT"
        logger.info(f"API Request - Client: {client_short}, PT Hash: {pt_hash}, CT: {ciphertext}, Remaining: {remaining}")
        
        return {
            "plaintext": plaintext_hex,
            "ciphertext": ciphertext,
            "queries_remaining": str(remaining),
            "rate_limit": str(RATE_LIMIT_PER_DAY)
        }
    except ValueError as ve:
        logger.warning(f"API Bad Input (post-validation?): {plaintext_hex} - Error: {ve}")
        raise HTTPException(status_code=400, detail=f"Invalid input format: {ve}")
    except Exception as e:
        logger.exception(f"API Encryption failed for input {plaintext_hex}")
        raise HTTPException(status_code=500, detail="Internal server error during encryption.")

