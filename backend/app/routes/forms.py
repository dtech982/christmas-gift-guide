from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime
import json
import logging

from app.database import get_db
from app.models import (
    FormResponse, SessionParticipant, Session as SessionModel,
    SensitiveData, ActivityLog, ActivityActionEnum, ParticipantStatusEnum
)
from app.schemas import QuestionnaireSubmitRequest, QuestionnaireResponse
from app.utils.security import (
    encrypt_field, hash_name, hash_ip, verify_token
)
from app.utils.email import send_email_verification
from app.routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

def get_client_ip(request: Request) -> str:
    """Extract client IP from request"""
    return request.client.host if request.client else "unknown"

# ============================================================================
# SUBMIT QUESTIONNAIRE
# ============================================================================

@router.post("/submit", response_model=dict, status_code=201, tags=["forms"])
async def submit_questionnaire(
    request: Request,
    form_data: QuestionnaireSubmitRequest,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Submit a questionnaire for a session
    
    Can be filled by self or on behalf of another person (proxy).
    Encrypts sensitive data (name, address) before storing.
    """
    try:
        current_user = get_current_user(token, db)
        
        # Verify session exists and user is approved member
        session = db.query(SessionModel).filter(
            SessionModel.id == form_data.session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        participant = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.account_id == current_user.id
        ).first()
        
        if not participant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this session"
            )
        
        if participant.status != ParticipantStatusEnum.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your membership is pending approval"
            )
        
        # Check if questionnaire already exists
        existing = db.query(FormResponse).filter(
            FormResponse.session_id == session.id,
            FormResponse.account_id == current_user.id
        ).first()
        
        if existing and existing.is_submitted:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already submitted a questionnaire for this session"
            )
        
        # Encrypt sensitive data
        name_hash = hash_name(form_data.name)
        
        # Prepare questionnaire responses (non-sensitive, encrypted in SensitiveData table)
        responses = {
            "free_time_activities": form_data.free_time_activities,
            "aesthetic_ranking": form_data.aesthetic_ranking,
            "values": form_data.values,
            "lifestyle_gap": form_data.lifestyle_gap,
            "gift_preference": form_data.gift_preference,
            "avoid_items": form_data.avoid_items,
            "avoid_text": form_data.avoid_text,
            "color_material": form_data.color_material,
            "seasonal_focus": form_data.seasonal_focus,
            "open_thoughts": form_data.open_thoughts
        }
        
        # Encrypt responses
        responses_json_str = json.dumps(responses)
        responses_encrypted, responses_iv, responses_salt, responses_tag = encrypt_field(responses_json_str)
        
        # Create or update form response
        if existing:
            # Update existing draft
            form_response = existing
            form_response.responses_json = json.dumps({
                "ciphertext": responses_encrypted,
                "iv": responses_iv,
                "salt": responses_salt,
                "tag": responses_tag
            })
            form_response.is_submitted = True
            form_response.updated_at = datetime.utcnow()
        else:
            # Create new
            form_response = FormResponse(
                account_id=current_user.id,
                session_id=session.id,
                fill_type=form_data.fill_type,
                name_hash=name_hash,
                age_range=form_data.age_range,
                responses_json=json.dumps({
                    "ciphertext": responses_encrypted,
                    "iv": responses_iv,
                    "salt": responses_salt,
                    "tag": responses_tag
                }),
                is_submitted=True
            )
            db.add(form_response)
        
        db.flush()  # Get ID before committing
        
        # Encrypt and store sensitive data (name + address)
        name_enc, name_iv, name_salt, name_tag = encrypt_field(form_data.name)
        address_enc, address_iv, address_salt, address_tag = encrypt_field(form_data.shipping_address)
        
        # Check if sensitive data already exists
        sensitive = db.query(SensitiveData).filter(
            SensitiveData.account_id == current_user.id
        ).first()
        
        if sensitive:
            # Update
            sensitive.encrypted_address = address_enc.encode() if isinstance(address_enc, str) else address_enc
            sensitive.address_iv = address_iv.encode() if isinstance(address_iv, str) else address_iv
            sensitive.address_salt = address_salt.encode() if isinstance(address_salt, str) else address_salt
            sensitive.address_tag = address_tag.encode() if isinstance(address_tag, str) else address_tag
            sensitive.updated_at = datetime.utcnow()
        else:
            # Create new
            sensitive = SensitiveData(
                account_id=current_user.id,
                encrypted_email=current_user.email.encode(),
                email_iv=b"test",  # Placeholder, would be encrypted in production
                email_salt=b"test",
                email_tag=b"test",
                encrypted_address=address_enc.encode() if isinstance(address_enc, str) else address_enc,
                address_iv=address_iv.encode() if isinstance(address_iv, str) else address_iv,
                address_salt=address_salt.encode() if isinstance(address_salt, str) else address_salt,
                address_tag=address_tag.encode() if isinstance(address_tag, str) else address_tag
            )
            db.add(sensitive)
        
        # Log activity
        activity = ActivityLog(
            account_id=current_user.id,
            session_id=session.id,
            action=ActivityActionEnum.FILL_FORM,
            ip_hash=hash_ip(get_client_ip(request)),
            resource_type="FormResponse",
            resource_id=form_response.id,
            details={"fill_type": form_data.fill_type, "age_range": form_data.age_range}
        )
        db.add(activity)
        db.commit()
        
        logger.info(f"Questionnaire submitted by {current_user.email} for session {session.session_code}")
        
        return {
            "message": "Questionnaire submitted successfully",
            "form_id": form_response.id,
            "session_id": session.id,
            "submitted_at": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Submit questionnaire error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Error submitting questionnaire")

# ============================================================================
# GET OWN QUESTIONNAIRE
# ============================================================================

@router.get("/my-response/{session_id}", response_model=dict, tags=["forms"])
async def get_my_response(
    session_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """Get your own questionnaire response"""
    try:
        current_user = get_current_user(token, db)
        
        form_response = db.query(FormResponse).filter(
            FormResponse.session_id == session_id,
            FormResponse.account_id == current_user.id
        ).first()
        
        if not form_response:
            raise HTTPException(status_code=404, detail="No questionnaire found")
        
        return {
            "id": form_response.id,
            "session_id": form_response.session_id,
            "fill_type": form_response.fill_type,
            "age_range": form_response.age_range,
            "is_submitted": form_response.is_submitted,
            "created_at": form_response.created_at.isoformat(),
            "updated_at": form_response.updated_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get my response error: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving response")

# ============================================================================
# UPDATE QUESTIONNAIRE
# ============================================================================

@router.put("/update/{form_id}", response_model=dict, tags=["forms"])
async def update_questionnaire(
    request: Request,
    form_id: str,
    form_data: QuestionnaireSubmitRequest,
    token: str,
    db: Session = Depends(get_db)
):
    """Update an existing questionnaire"""
    try:
        current_user = get_current_user(token, db)
        
        form_response = db.query(FormResponse).filter(
            FormResponse.id == form_id,
            FormResponse.account_id == current_user.id
        ).first()
        
        if not form_response:
            raise HTTPException(status_code=404, detail="Questionnaire not found")
        
        # Encrypt new responses
        responses = {
            "free_time_activities": form_data.free_time_activities,
            "aesthetic_ranking": form_data.aesthetic_ranking,
            "values": form_data.values,
            "lifestyle_gap": form_data.lifestyle_gap,
            "gift_preference": form_data.gift_preference,
            "avoid_items": form_data.avoid_items,
            "avoid_text": form_data.avoid_text,
            "color_material": form_data.color_material,
            "seasonal_focus": form_data.seasonal_focus,
            "open_thoughts": form_data.open_thoughts
        }
        
        responses_json_str = json.dumps(responses)
        responses_encrypted, responses_iv, responses_salt, responses_tag = encrypt_field(responses_json_str)
        
        # Update form
        form_response.responses_json = json.dumps({
            "ciphertext": responses_encrypted,
            "iv": responses_iv,
            "salt": responses_salt,
            "tag": responses_tag
        })
        form_response.updated_at = datetime.utcnow()
        
        # Update address if provided
        if form_data.shipping_address:
            address_enc, address_iv, address_salt, address_tag = encrypt_field(form_data.shipping_address)
            
            sensitive = db.query(SensitiveData).filter(
                SensitiveData.account_id == current_user.id
            ).first()
            
            if sensitive:
                sensitive.encrypted_address = address_enc.encode() if isinstance(address_enc, str) else address_enc
                sensitive.address_iv = address_iv.encode() if isinstance(address_iv, str) else address_iv
                sensitive.address_salt = address_salt.encode() if isinstance(address_salt, str) else address_salt
                sensitive.address_tag = address_tag.encode() if isinstance(address_tag, str) else address_tag
                sensitive.updated_at = datetime.utcnow()
        
        # Log activity
        activity = ActivityLog(
            account_id=current_user.id,
            session_id=form_response.session_id,
            action=ActivityActionEnum.EDIT_RESPONSE,
            ip_hash=hash_ip(get_client_ip(request)),
            resource_type="FormResponse",
            resource_id=form_response.id
        )
        db.add(activity)
        db.commit()
        
        logger.info(f"Questionnaire updated by {current_user.email}")
        
        return {
            "message": "Questionnaire updated successfully",
            "updated_at": form_response.updated_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update questionnaire error: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Error updating questionnaire")