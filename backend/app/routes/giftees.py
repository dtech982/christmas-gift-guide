from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from app.database import get_db
from app.models import (
    GifteeAssignment, TwoFAToken, SessionParticipant, FormResponse,
    Session as SessionModel, Account, SensitiveData, AddressAccessLog,
    ActivityLog, ActivityActionEnum, ParticipantStatusEnum, 
    GifteeAssignmentStatusEnum
)
from app.schemas import ClaimGifteeRequest, ClaimGifteeResponse, Verify2FARequest, Verify2FAResponse
from app.utils.security import (
    generate_2fa_token, hash_email, hash_ip, decrypt_field, verify_token
)
from app.utils.email import send_2fa_email
from app.config import settings
from app.routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

def get_client_ip(request: Request) -> str:
    """Extract client IP from request"""
    return request.client.host if request.client else "unknown"

# ============================================================================
# CLAIM GIFTEE
# ============================================================================

@router.post("/claim", response_model=ClaimGifteeResponse, tags=["giftees"])
async def claim_giftee(
    request: Request,
    claim_req: ClaimGifteeRequest,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Claim a giftee and initiate 2FA verification
    
    Only one person per giftee.
    2FA link sent to giver's email.
    """
    try:
        client_ip = get_client_ip(request)
        current_user = get_current_user(token, db)
        
        # Verify session
        session = db.query(SessionModel).filter(
            SessionModel.id == claim_req.session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Verify giver is approved member
        giver_participant = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.account_id == current_user.id,
            SessionParticipant.status == ParticipantStatusEnum.APPROVED
        ).first()
        
        if not giver_participant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not approved to participate"
            )
        
        # Verify recipient is approved member
        recipient_participant = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.account_id == claim_req.recipient_account_id,
            SessionParticipant.status == ParticipantStatusEnum.APPROVED
        ).first()
        
        if not recipient_participant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Recipient not found or not approved"
            )
        
        # Prevent self-gifting
        if current_user.id == claim_req.recipient_account_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot gift to yourself"
            )
        
        # Check if recipient already has a giftee assignment
        existing = db.query(GifteeAssignment).filter(
            GifteeAssignment.session_id == session.id,
            GifteeAssignment.recipient_account_id == claim_req.recipient_account_id,
            GifteeAssignment.status != GifteeAssignmentStatusEnum.CANCELLED
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This person already has a gift assignment"
            )
        
        # Check if giver already claimed someone
        giver_assignment = db.query(GifteeAssignment).filter(
            GifteeAssignment.session_id == session.id,
            GifteeAssignment.giver_account_id == current_user.id,
            GifteeAssignment.status != GifteeAssignmentStatusEnum.CANCELLED
        ).first()
        
        if giver_assignment:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have already claimed a giftee"
            )
        
        # Create assignment
        assignment = GifteeAssignment(
            session_id=session.id,
            giver_account_id=current_user.id,
            recipient_account_id=claim_req.recipient_account_id,
            status=GifteeAssignmentStatusEnum.CLAIMED
        )
        
        db.add(assignment)
        db.flush()
        
        # Generate 2FA token
        twofa_token = generate_2fa_token()
        twofa_link = f"{settings.FRONTEND_URL}/verify-2fa?token={twofa_token}"
        
        # Store 2FA token
        token_record = TwoFAToken(
            giftee_assignment_id=assignment.id,
            giver_account_id=current_user.id,
            token=twofa_token
        )
        db.add(token_record)
        
        # Get recipient name for email
        recipient = db.query(Account).filter(
            Account.id == claim_req.recipient_account_id
        ).first()
        
        # Log activity
        activity = ActivityLog(
            account_id=current_user.id,
            session_id=session.id,
            action=ActivityActionEnum.CLAIM_GIFTEE,
            ip_hash=hash_ip(client_ip),
            resource_type="GifteeAssignment",
            resource_id=assignment.id,
            details={"recipient_id": claim_req.recipient_account_id}
        )
        db.add(activity)
        db.commit()
        
        # Send 2FA email
        email_sent = send_2fa_email(
            current_user.email,
            twofa_link,
            recipient.email if recipient else "Recipient"
        )
        
        logger.info(f"Giftee claimed: {current_user.id} → {claim_req.recipient_account_id}")
        
        return ClaimGifteeResponse(
            message="Giftee claimed. Check your email for verification link.",
            assignment_id=assignment.id,
            verification_email_sent=email_sent,
            twofa_token_sent=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Claim giftee error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Error claiming giftee")

# ============================================================================
# VERIFY 2FA & GET ADDRESS
# ============================================================================

@router.post("/verify-2fa", response_model=Verify2FAResponse, tags=["giftees"])
async def verify_2fa(
    request: Request,
    verify_req: Verify2FARequest,
    db: Session = Depends(get_db)
):
    """
    Verify 2FA token and get recipient's shipping address
    
    Token must be valid and not expired.
    After verification, address stays visible during session.
    """
    try:
        client_ip = get_client_ip(request)
        
        # Find token
        token_record = db.query(TwoFAToken).filter(
            TwoFAToken.token == verify_req.token
        ).first()
        
        if not token_record:
            logger.warning(f"Invalid 2FA token attempt from {client_ip}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired verification link"
            )
        
        # Check if token expired
        if datetime.utcnow() > token_record.expires_at:
            logger.warning(f"Expired 2FA token from {client_ip}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Verification link has expired"
            )
        
        # Check if already used
        if token_record.used:
            logger.warning(f"Reuse of 2FA token from {client_ip}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Verification link already used"
            )
        
        # Get assignment
        assignment = db.query(GifteeAssignment).filter(
            GifteeAssignment.id == token_record.giftee_assignment_id
        ).first()
        
        if not assignment:
            raise HTTPException(status_code=404, detail="Assignment not found")
        
        # Get recipient info
        recipient = db.query(Account).filter(
            Account.id == assignment.recipient_account_id
        ).first()
        
        recipient_form = db.query(FormResponse).filter(
            FormResponse.account_id == assignment.recipient_account_id,
            FormResponse.session_id == assignment.session_id
        ).first()
        
        if not recipient_form:
            raise HTTPException(status_code=404, detail="Recipient info not found")
        
        # Get encrypted address
        sensitive = db.query(SensitiveData).filter(
            SensitiveData.account_id == assignment.recipient_account_id
        ).first()
        
        if not sensitive:
            raise HTTPException(status_code=404, detail="Address not found")
        
        # Decrypt address
        try:
            address = decrypt_field(
                sensitive.encrypted_address.decode() if isinstance(sensitive.encrypted_address, bytes) else sensitive.encrypted_address,
                sensitive.address_iv.decode() if isinstance(sensitive.address_iv, bytes) else sensitive.address_iv,
                sensitive.address_salt.decode() if isinstance(sensitive.address_salt, bytes) else sensitive.address_salt,
                sensitive.address_tag.decode() if isinstance(sensitive.address_tag, bytes) else sensitive.address_tag
            )
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise HTTPException(status_code=500, detail="Error retrieving address")
        
        # Mark token as used
        token_record.used = True
        token_record.used_at = datetime.utcnow()
        
        # Mark assignment as verified
        assignment.twofa_verified_at = datetime.utcnow()
        assignment.status = GifteeAssignmentStatusEnum.VERIFIED
        
        # Log access
        access_log = AddressAccessLog(
            giftee_assignment_id=assignment.id,
            giver_email_hash=hash_email(recipient.email),  # Hash of giver
            recipient_email_hash=hash_email(recipient.email),  # Hash of recipient
            action="address_viewed",
            ip_hash=hash_ip(client_ip)
        )
        db.add(access_log)
        
        activity = ActivityLog(
            account_id=assignment.giver_account_id,
            session_id=assignment.session_id,
            action=ActivityActionEnum.TWOFA_VERIFIED,
            ip_hash=hash_ip(client_ip),
            resource_type="GifteeAssignment",
            resource_id=assignment.id
        )
        db.add(activity)
        db.commit()
        
        logger.info(f"2FA verified for assignment {assignment.id}")
        
        return Verify2FAResponse(
            message="Verified successfully. Here is the recipient's address.",
            assignment_id=assignment.id,
            recipient_name=recipient.email,  # In production, decrypt name
            recipient_age_range=recipient_form.age_range,
            shipping_address=address,
            verified_at=datetime.utcnow()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Verify 2FA error: {e}")
        raise HTTPException(status_code=500, detail="Error verifying")

# ============================================================================
# GET GIFTEE ASSIGNMENTS (What I'm Gifting)
# ============================================================================

@router.get("/session/{session_id}/my-assignments", tags=["giftees"])
async def get_my_assignments(
    session_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Get your giftee assignments for a session"""
    try:
        current_user = get_current_user(token, db)
        
        assignments = db.query(GifteeAssignment).filter(
            GifteeAssignment.session_id == session_id,
            GifteeAssignment.giver_account_id == current_user.id
        ).all()
        
        return {
            "session_id": session_id,
            "assignments": [
                {
                    "id": a.id,
                    "recipient_id": a.recipient_account_id,
                    "status": a.status,
                    "claimed_at": a.claimed_at.isoformat(),
                    "verified_at": a.twofa_verified_at.isoformat() if a.twofa_verified_at else None
                }
                for a in assignments
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get assignments error: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving assignments")