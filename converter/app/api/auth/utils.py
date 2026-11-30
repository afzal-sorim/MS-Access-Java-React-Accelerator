import logging
import os
import secrets
from datetime import datetime, timedelta
from typing import Any, Union, Optional  # noqa: F401  (re-exported)

from jose import jwt
from pydantic import BaseModel, EmailStr  # noqa: F401
import bcrypt

_log = logging.getLogger(__name__)

# JWT configuration from environment variables (.env / secrets manager).
# Never fall back to a hardcoded key: if SESSION_SECRET is missing, use a
# random per-process key (tokens then expire on restart) and warn loudly.
_INSECURE_DEFAULTS = {"", "super-secret-key-change-in-production",
                      "your-super-secret-key-change-in-production"}
SECRET_KEY = os.environ.get("SESSION_SECRET", "").strip()
if SECRET_KEY in _INSECURE_DEFAULTS:
    SECRET_KEY = secrets.token_urlsafe(48)
    _log.warning("SESSION_SECRET not set (or placeholder) - using an ephemeral random key. "
                 "Set SESSION_SECRET in .env or your secrets manager.")
ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.environ.get("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

class Token(BaseModel):
    access_token: str
    token_type: str
    refresh_token: Optional[str] = None

class TokenData(BaseModel):
    email: Optional[str] = None
    user_id: Optional[str] = None

class UserOut(BaseModel):
    id: str
    email: str
    name: str
    profile_image: Optional[str] = None
    auth_provider: str

def get_password_hash(password: str) -> str:
    """Generate a hash for a plain password."""
    # Direct bcrypt usage is safer than passlib's wrapper in some environments
    byte_pwd = password.encode('utf-8')[:72] # Bcrypt limit
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(byte_pwd, salt).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode('utf-8')[:72],
            hashed_password.encode('utf-8')
        )
    except Exception:
        return False

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a new JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict) -> str:
    """Create a new JWT refresh token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "refresh": True})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except Exception:
        return None
