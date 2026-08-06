import os
import secrets
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Optional
from functools import lru_cache

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import jwt
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# PASSWORD HASHING
# ============================================================================

from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto",
)

def hash_password(password: str) -> str:
    """Hash password using Argon2"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)

# ============================================================================
# ENCRYPTION & DECRYPTION (AES-256-GCM)
# ============================================================================

@lru_cache(maxsize=1)
def get_master_key() -> bytes:
    """Get master encryption key from environment"""
    key = os.getenv("ENCRYPTION_KEY")
    if not key:
        raise ValueError("ENCRYPTION_KEY not set in environment")
    if len(key) != 64:
        raise ValueError("ENCRYPTION_KEY must be 64 hex characters (32 bytes)")
    return bytes.fromhex(key)

def encrypt_field(plaintext: str, master_key: Optional[bytes] = None) -> tuple:
    """
    Encrypt data using AES-256-GCM
    Returns: (ciphertext_hex, iv_hex, tag_hex)
    Simplified - no PBKDF2 needed
    """
    if master_key is None:
        master_key = get_master_key()
    
    iv = secrets.token_bytes(12)
    cipher = AESGCM(master_key)
    plaintext_bytes = plaintext.encode('utf-8')
    
    ciphertext = cipher.encrypt(iv, plaintext_bytes, None)
    
    # Last 16 bytes is tag
    tag = ciphertext[-16:]
    ciphertext_only = ciphertext[:-16]
    
    return (
        ciphertext_only.hex(),
        iv.hex(),
        tag.hex()
    )

def decrypt_field(ciphertext_hex: str, iv_hex: str, tag_hex: str, master_key: Optional[bytes] = None) -> str:
    """
    Decrypt data using AES-256-GCM
    """
    if master_key is None:
        master_key = get_master_key()
    
    try:
        ciphertext = bytes.fromhex(ciphertext_hex)
        iv = bytes.fromhex(iv_hex)
        tag = bytes.fromhex(tag_hex)
        
        cipher = AESGCM(master_key)
        plaintext_bytes = cipher.decrypt(iv, ciphertext + tag, None)
        
        return plaintext_bytes.decode('utf-8')
    except Exception as e:
        logger.error(f"Decryption failed: {e}")
        raise ValueError("Decryption failed - data may be corrupted")

# ============================================================================
# HASHING (HMAC for non-PII field indexing)
# ============================================================================

def hash_email(email: str) -> str:
    """Create HMAC hash of email for indexing"""
    secret = os.getenv("HMAC_SECRET", "default-secret")
    return hmac.new(
        secret.encode(),
        email.lower().encode(),
        hashlib.sha256
    ).hexdigest()

def hash_name(name: str) -> str:
    """Create HMAC hash of name for indexing"""
    secret = os.getenv("HMAC_SECRET", "default-secret")
    return hmac.new(
        secret.encode(),
        name.encode(),
        hashlib.sha256
    ).hexdigest()

def hash_ip(ip_address: str) -> str:
    """Create HMAC hash of IP address for logging"""
    secret = os.getenv("HMAC_SECRET", "default-secret")
    return hmac.new(
        secret.encode(),
        ip_address.encode(),
        hashlib.sha256
    ).hexdigest()

# ============================================================================
# JWT TOKENS
# ============================================================================

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 120

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> dict:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token expired")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid token")

# ============================================================================
# EMAIL VERIFICATION TOKENS
# ============================================================================

def generate_email_verification_token(email: str) -> str:
    """Generate email verification token (expires in 1 hour)"""
    expires = datetime.now(timezone.utc) + timedelta(hours=1)
    data = {"email": email, "exp": expires}
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

def verify_email_token(token: str) -> str:
    """Verify email token and return email"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("email")
        if not email:
            raise ValueError("Invalid token")
        return email
    except jwt.ExpiredSignatureError:
        raise ValueError("Email verification link expired")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid email verification link")

# ============================================================================
# 2FA TOKENS
# ============================================================================

def generate_2fa_token() -> str:
    """Generate secure 2FA token"""
    return secrets.token_urlsafe(32)

def generate_session_code() -> str:
    """Generate 6-character session code"""
    chars = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
    return "".join(secrets.choice(chars) for _ in range(6))

# ============================================================================
# CSRF PROTECTION
# ============================================================================

def generate_csrf_token() -> str:
    """Generate CSRF token"""
    return secrets.token_urlsafe(32)

def verify_csrf_token(token: str, session_csrf: str) -> bool:
    """Verify CSRF token using constant-time comparison"""
    return hmac.compare_digest(token, session_csrf)

# ============================================================================
# PASSWORD VALIDATION
# ============================================================================

def validate_password_strength(password: str) -> tuple:
    """
    Validate password meets requirements:
    - Min 12 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    """
    if len(password) < 12:
        return False, "Password must be at least 12 characters"
    
    if not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter"
    
    if not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter"
    
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one digit"
    
    special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
    if not any(c in special_chars for c in password):
        return False, "Password must contain at least one special character"
    
    return True, "Password is valid"

# ============================================================================
# RATE LIMITING HELPERS
# ============================================================================

def get_rate_limit_key(email: str, action: str) -> str:
    """Generate rate limit key"""
    return f"rate_limit:{action}:{email}"

def check_rate_limit(db, email: str, action: str, max_attempts: int, window_minutes: int) -> tuple:
    """
    Check if user has exceeded rate limit
    Returns: (is_allowed, error_message)
    """
    from app.models import FailedLoginAttempt
    from datetime import datetime as dt
    
    if action == "login":
        cutoff = dt.utcnow() - timedelta(minutes=window_minutes)
        attempts = db.query(FailedLoginAttempt).filter(
            FailedLoginAttempt.email == email,
            FailedLoginAttempt.attempted_at > cutoff
        ).count()
        
        if attempts >= max_attempts:
            return False, f"Too many login attempts. Try again in {window_minutes} minutes."
    
    return True, None