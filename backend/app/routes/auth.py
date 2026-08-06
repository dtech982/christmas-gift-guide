from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from app.database import get_db
from app.models import Account, ActivityLog, FailedLoginAttempt, ActivityActionEnum
from app.schemas import SignUpRequest, LoginRequest, TokenResponse, VerifyEmailResponse
from app.utils.security import (
    hash_password, verify_password, hash_email,
    create_access_token, generate_email_verification_token,
    verify_email_token, hash_ip, check_rate_limit
)
from app.utils.email import send_email_verification
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

def get_client_ip(request: Request) -> str:
    """Extract client IP from request"""
    return request.client.host if request.client else "unknown"

# ============================================================================
# SIGNUP
# ============================================================================

@router.post("/signup", response_model=dict, status_code=201, tags=["auth"])
async def signup(request: Request, user: SignUpRequest, db: Session = Depends(get_db)):
    """
    Create a new account
    
    Requires:
    - email: valid email address
    - password: min 12 chars, uppercase, lowercase, number, special char
    """
    try:
        client_ip = get_client_ip(request)
        
        # Check if email already exists
        existing_user = db.query(Account).filter(Account.email == user.email.lower()).first()
        if existing_user:
            logger.warning(f"Signup attempt with existing email: {user.email}")
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered"
            )
        
        # Create new account
        email_hash = hash_email(user.email.lower())
        password_hash = hash_password(user.password)
        
        new_account = Account(
            email=user.email.lower(),
            email_hash=email_hash,
            password_hash=password_hash,
            email_verified=False
        )
        
        db.add(new_account)
        db.commit()
        db.refresh(new_account)
        
        # Log activity
        activity = ActivityLog(
            account_id=new_account.id,
            action=ActivityActionEnum.SIGNUP,
            ip_hash=hash_ip(client_ip),
            details={"email": user.email}
        )
        db.add(activity)
        db.commit()
        
        # Send verification email
        verification_token = generate_email_verification_token(user.email.lower())
        verification_link = f"{settings.FRONTEND_URL}/verify-email?token={verification_token}"
        
        send_email_verification(user.email.lower(), verification_link)
        
        logger.info(f"New account created: {user.email}")
        
        return {
            "message": "Account created successfully. Check your email to verify.",
            "account_id": new_account.id,
            "email": user.email,
            "verification_sent": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Signup error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Error creating account")

# ============================================================================
# LOGIN
# ============================================================================

@router.post("/login", response_model=TokenResponse, tags=["auth"])
async def login(request: Request, credentials: LoginRequest, db: Session = Depends(get_db)):
    """
    Login with email and password
    
    Returns JWT access token if successful
    """
    try:
        client_ip = get_client_ip(request)
        
        # Rate limiting
        is_allowed, error_msg = check_rate_limit(
            db, credentials.email.lower(), "login",
            settings.MAX_LOGIN_ATTEMPTS,
            settings.LOGIN_ATTEMPT_WINDOW_MINUTES
        )
        
        if not is_allowed:
            # Log rate limit hit
            activity = ActivityLog(
                action=ActivityActionEnum.LOGIN,
                ip_hash=hash_ip(client_ip),
                details={"email": credentials.email, "reason": "rate_limited"}
            )
            db.add(activity)
            db.commit()
            
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=error_msg
            )
        
        # Find account
        account = db.query(Account).filter(
            Account.email == credentials.email.lower()
        ).first()
        
        if not account or not verify_password(credentials.password, account.password_hash):
            # Log failed attempt
            failed = FailedLoginAttempt(
                email=credentials.email.lower(),
                ip_address_hash=hash_ip(client_ip)
            )
            db.add(failed)
            
            activity = ActivityLog(
                action=ActivityActionEnum.LOGIN,
                ip_hash=hash_ip(client_ip),
                details={"email": credentials.email, "reason": "invalid_credentials"}
            )
            db.add(activity)
            db.commit()
            
            logger.warning(f"Failed login attempt: {credentials.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        if account.account_status != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is not active"
            )
        
        if not account.email_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email not verified. Check your inbox for verification link."
            )
        
        # Create access token
        access_token = create_access_token(data={"sub": account.id, "email": account.email})
        
        # Log successful login
        activity = ActivityLog(
            account_id=account.id,
            action=ActivityActionEnum.LOGIN,
            ip_hash=hash_ip(client_ip),
            details={"email": account.email}
        )
        db.add(activity)
        db.commit()
        
        logger.info(f"Login successful: {credentials.email}")
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Error during login")

# ============================================================================
# EMAIL VERIFICATION
# ============================================================================

@router.post("/verify-email", response_model=VerifyEmailResponse, tags=["auth"])
async def verify_email(request: Request, token: str, db: Session = Depends(get_db)):
    """
    Verify email with token from verification link
    """
    try:
        # Verify token and get email
        email = verify_email_token(token)
        
        # Find account
        account = db.query(Account).filter(Account.email == email).first()
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Account not found"
            )
        
        if account.email_verified:
            return VerifyEmailResponse(
                message="Email already verified",
                email=email
            )
        
        # Mark email as verified
        account.email_verified = True
        account.updated_at = datetime.utcnow()
        
        activity = ActivityLog(
            account_id=account.id,
            action=ActivityActionEnum.EMAIL_VERIFIED,
            ip_hash=hash_ip(get_client_ip(request)),
            details={"email": email}
        )
        db.add(activity)
        db.commit()
        
        logger.info(f"Email verified: {email}")
        
        return VerifyEmailResponse(
            message="Email verified successfully. You can now login.",
            email=email
        )
        
    except ValueError as e:
        logger.warning(f"Email verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Email verification error: {e}")
        raise HTTPException(status_code=500, detail="Error verifying email")

# ============================================================================
# GET CURRENT USER
# ============================================================================

def get_current_user(token: str, db: Session = Depends(get_db)):
    """Dependency to get current authenticated user"""
    from app.utils.security import verify_token
    
    try:
        payload = verify_token(token)
        account_id = payload.get("sub")
        
        if not account_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        
        account = db.query(Account).filter(Account.id == account_id).first()
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return account
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

@router.get("/me", tags=["auth"])
async def get_me(current_user: Account = Depends(get_current_user)):
    """Get current authenticated user info"""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "email_verified": current_user.email_verified,
        "created_at": current_user.created_at
    }