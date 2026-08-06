from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from app.database import get_db
from app.models import (
    Session as SessionModel, Account, SessionParticipant, FormResponse,
    ActivityLog, FailedJoinAttempt, ActivityActionEnum, ParticipantStatusEnum
)
from app.schemas import (
    CreateSessionRequest, CreateSessionResponse, JoinSessionRequest,
    JoinSessionResponse, SessionInfo
)
from app.utils.security import (
    generate_session_code, hash_ip, verify_token
)
from app.utils.email import send_organizer_notification, send_member_approval_email
from app.config import settings
from app.routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

def get_client_ip(request: Request) -> str:
    """Extract client IP from request"""
    return request.client.host if request.client else "unknown"

# ============================================================================
# CREATE SESSION (Organizer)
# ============================================================================

@router.post("/create", response_model=CreateSessionResponse, status_code=201, tags=["sessions"])
async def create_session(
    request: Request,
    session_req: CreateSessionRequest,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Create a new gift guide session
    
    Only organizers can create sessions.
    Returns a 6-character session code to share.
    """
    try:
        # Get current user
        current_user = get_current_user(token, db)
        
        # Generate unique session code
        session_code = generate_session_code()
        
        # Ensure code is unique
        while db.query(SessionModel).filter(SessionModel.session_code == session_code).first():
            session_code = generate_session_code()
        
        # Create session
        new_session = SessionModel(
            session_code=session_code,
            session_name=session_req.session_name,
            organizer_id=current_user.id,
            requires_approval=session_req.requires_approval
        )
        
        db.add(new_session)
        db.flush()  # Get session ID before committing
        
        # Add organizer as participant (auto-approved)
        organizer_participant = SessionParticipant(
            session_id=new_session.id,
            account_id=current_user.id,
            status=ParticipantStatusEnum.APPROVED,
            approved_at=datetime.utcnow(),
            approved_by=current_user.id
        )
        
        db.add(organizer_participant)
        
        # Log activity
        activity = ActivityLog(
            account_id=current_user.id,
            session_id=new_session.id,
            action=ActivityActionEnum.JOIN_APPROVED,
            ip_hash=hash_ip(get_client_ip(request)),
            details={"session_code": session_code, "role": "organizer"}
        )
        db.add(activity)
        db.commit()
        
        logger.info(f"Session created: {session_code} by {current_user.email}")
        
        return CreateSessionResponse(
            session_id=new_session.id,
            session_code=session_code,
            session_name=session_req.session_name,
            message=f"Session created successfully. Share code: {session_code}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create session error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Error creating session")

# ============================================================================
# JOIN SESSION
# ============================================================================

@router.post("/join", response_model=JoinSessionResponse, status_code=200, tags=["sessions"])
async def join_session(
    request: Request,
    join_req: JoinSessionRequest,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Join an existing gift guide session with a session code
    
    If organizer requires approval, user waits for approval.
    If no approval required, user is auto-approved.
    """
    try:
        client_ip = get_client_ip(request)
        current_user = get_current_user(token, db)
        
        # Find session by code
        session = db.query(SessionModel).filter(
            SessionModel.session_code == join_req.session_code.upper()
        ).first()
        
        if not session:
            # Log failed attempt
            failed = FailedJoinAttempt(
                session_code=join_req.session_code.upper(),
                attempted_email=current_user.email,
                ip_address_hash=hash_ip(client_ip),
                reason="invalid_code"
            )
            db.add(failed)
            db.commit()
            
            logger.warning(f"Join attempt with invalid code: {join_req.session_code}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session code not found"
            )
        
        if session.status != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Session is no longer active"
            )
        
        # Check if already a member
        existing = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.account_id == current_user.id
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You are already a member of this session"
            )
        
        # Determine approval status
        if session.requires_approval:
            status_val = ParticipantStatusEnum.PENDING_APPROVAL
            approved_at = None
        else:
            status_val = ParticipantStatusEnum.APPROVED
            approved_at = datetime.utcnow()
        
        # Add participant
        participant = SessionParticipant(
            session_id=session.id,
            account_id=current_user.id,
            status=status_val,
            approved_at=approved_at,
            approved_by=session.organizer_id if not session.requires_approval else None
        )
        
        db.add(participant)
        
        # Log activity
        activity = ActivityLog(
            account_id=current_user.id,
            session_id=session.id,
            action=ActivityActionEnum.JOIN_ATTEMPTED,
            ip_hash=hash_ip(client_ip),
            details={"session_code": session.session_code}
        )
        db.add(activity)
        db.commit()
        
        # Send notification to organizer if approval required
        if session.requires_approval:
            organizer = db.query(Account).filter(Account.id == session.organizer_id).first()
            if organizer:
                send_organizer_notification(
                    organizer.email,
                    current_user.email,
                    datetime.utcnow().isoformat()
                )
        
        logger.info(f"User {current_user.email} joined session {session.session_code}")
        
        return JoinSessionResponse(
            message="Joined session successfully" if not session.requires_approval else "Waiting for organizer approval",
            requires_approval=session.requires_approval,
            session_name=session.session_name
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Join session error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Error joining session")

# ============================================================================
# GET SESSION INFO
# ============================================================================

@router.get("/{session_id}", response_model=SessionInfo, tags=["sessions"])
async def get_session(
    session_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Get information about a session"""
    try:
        current_user = get_current_user(token, db)
        
        session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if user is member
        is_member = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.account_id == current_user.id
        ).first()
        
        if not is_member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this session"
            )
        
        return SessionInfo(
            id=session.id,
            session_code=session.session_code,
            session_name=session.session_name,
            organizer_id=session.organizer_id,
            requires_approval=session.requires_approval,
            created_at=session.created_at,
            status=session.status
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get session error: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving session")

# ============================================================================
# ORGANIZER: LIST PENDING APPROVALS
# ============================================================================

@router.get("/{session_id}/pending-approvals", tags=["sessions"])
async def get_pending_approvals(
    session_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Get list of members waiting for approval (organizer only)"""
    try:
        current_user = get_current_user(token, db)
        
        session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if user is organizer
        if session.organizer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizer can view pending approvals"
            )
        
        pending = db.query(SessionParticipant, Account).join(
            Account, SessionParticipant.account_id == Account.id
        ).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.status == ParticipantStatusEnum.PENDING_APPROVAL
        ).all()
        
        return {
            "session_id": session.id,
            "pending_members": [
                {
                    "account_id": p.SessionParticipant.account_id,
                    "email": p.Account.email,
                    "joined_at": p.SessionParticipant.joined_at.isoformat()
                }
                for p in pending
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get pending approvals error: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving pending approvals")

# ============================================================================
# ORGANIZER: APPROVE MEMBER
# ============================================================================

@router.post("/{session_id}/approve-member/{member_id}", tags=["sessions"])
async def approve_member(
    request: Request,
    session_id: str,
    member_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Approve a pending member (organizer only)"""
    try:
        current_user = get_current_user(token, db)
        
        session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if session.organizer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizer can approve members"
            )
        
        participant = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.account_id == member_id
        ).first()
        
        if not participant:
            raise HTTPException(status_code=404, detail="Member not found in session")
        
        if participant.status == ParticipantStatusEnum.APPROVED:
            return {"message": "Member already approved"}
        
        # Approve member
        participant.status = ParticipantStatusEnum.APPROVED
        participant.approved_at = datetime.utcnow()
        participant.approved_by = current_user.id
        
        # Log activity
        activity = ActivityLog(
            account_id=current_user.id,
            session_id=session.id,
            action=ActivityActionEnum.JOIN_APPROVED,
            ip_hash=hash_ip(get_client_ip(request)),
            details={"approved_member": member_id}
        )
        db.add(activity)
        db.commit()
        
        # Send approval email
        member = db.query(Account).filter(Account.id == member_id).first()
        if member:
            send_member_approval_email(
                member.email,
                session.session_name,
                f"{settings.FRONTEND_URL}/login"
            )
        
        logger.info(f"Member {member_id} approved in session {session.session_code}")
        
        return {"message": "Member approved successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Approve member error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Error approving member")

# ============================================================================
# ORGANIZER: BAN MEMBER
# ============================================================================

@router.post("/{session_id}/ban-member/{member_id}", tags=["sessions"])
async def ban_member(
    request: Request,
    session_id: str,
    member_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Ban a member from session (organizer only)"""
    try:
        current_user = get_current_user(token, db)
        
        session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if session.organizer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organizer can ban members"
            )
        
        participant = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.account_id == member_id
        ).first()
        
        if not participant:
            raise HTTPException(status_code=404, detail="Member not found in session")
        
        # Ban member
        participant.status = ParticipantStatusEnum.BANNED
        
        activity = ActivityLog(
            account_id=current_user.id,
            session_id=session.id,
            action=ActivityActionEnum.BAN_MEMBER,
            ip_hash=hash_ip(get_client_ip(request)),
            details={"banned_member": member_id}
        )
        db.add(activity)
        db.commit()
        
        logger.info(f"Member {member_id} banned from session {session.session_code}")
        
        return {"message": "Member banned successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ban member error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Error banning member")