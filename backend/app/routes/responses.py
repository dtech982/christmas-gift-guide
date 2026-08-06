from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
import json
import logging

from app.database import get_db
from app.models import (
    FormResponse, SessionParticipant, Session as SessionModel,
    ParticipantStatusEnum
)
from app.schemas import ResponseBrowseItem
from app.utils.security import verify_token, decrypt_field
from app.routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# ============================================================================
# BROWSE RESPONSES (Session Members Only)
# ============================================================================

@router.get("/session/{session_id}", tags=["responses"])
async def browse_responses(
    session_id: str,
    token: str,
    age_range: str = Query(None),
    limit: int = Query(100),
    offset: int = Query(0),
    db: Session = Depends(get_db)
):
    """
    Browse all questionnaire responses in a session
    
    Returns public responses (no names, no addresses).
    Only approved members can view.
    Can filter by age range.
    """
    try:
        current_user = get_current_user(token, db)
        
        # Verify session exists
        session = db.query(SessionModel).filter(
            SessionModel.id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if user is approved member
        participant = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session.id,
            SessionParticipant.account_id == current_user.id,
            SessionParticipant.status == ParticipantStatusEnum.APPROVED
        ).first()
        
        if not participant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not approved to view responses"
            )
        
        # Build query
        query = db.query(FormResponse).filter(
            FormResponse.session_id == session.id,
            FormResponse.is_submitted == True
        )
        
        # Filter by age range if provided
        if age_range:
            query = query.filter(FormResponse.age_range == age_range)
        
        # Get total count
        total = query.count()
        
        # Get paginated results
        forms = query.order_by(FormResponse.created_at.desc()).limit(limit).offset(offset).all()
        
        # Decrypt responses
        responses = []
        for form in forms:
            try:
                # Decrypt questionnaire responses
                encrypted_data = json.loads(form.responses_json)
                
                responses_str = decrypt_field(
                    encrypted_data["ciphertext"],
                    encrypted_data["iv"],
                    encrypted_data["salt"],
                    encrypted_data["tag"]
                )
                responses_data = json.loads(responses_str)
                
                responses.append({
                    "id": form.id,
                    "age_range": form.age_range,
                    "free_time_activities": responses_data.get("free_time_activities", []),
                    "aesthetic_ranking": responses_data.get("aesthetic_ranking", []),
                    "values": responses_data.get("values", []),
                    "lifestyle_gap": responses_data.get("lifestyle_gap"),
                    "gift_preference": responses_data.get("gift_preference", []),
                    "avoid_items": responses_data.get("avoid_items", []),
                    "color_material": responses_data.get("color_material", []),
                    "seasonal_focus": responses_data.get("seasonal_focus", []),
                    "open_thoughts": responses_data.get("open_thoughts"),
                    "created_at": form.created_at.isoformat()
                })
            except Exception as e:
                logger.error(f"Error decrypting response {form.id}: {e}")
                continue
        
        return {
            "session_id": session_id,
            "total": total,
            "limit": limit,
            "offset": offset,
            "responses": responses
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Browse responses error: {e}")
        raise HTTPException(status_code=500, detail="Error browsing responses")

# ============================================================================
# GET SINGLE RESPONSE (For Giftee Selection)
# ============================================================================

@router.get("/{form_id}/preview", tags=["responses"])
async def get_response_preview(
    form_id: str,
    token: str,
    db: Session = Depends(get_db)
):
    """
    Get a single response preview for giftee selection
    
    Returns questionnaire details but not name or address.
    """
    try:
        current_user = get_current_user(token, db)
        
        form = db.query(FormResponse).filter(
            FormResponse.id == form_id,
            FormResponse.is_submitted == True
        ).first()
        
        if not form:
            raise HTTPException(status_code=404, detail="Response not found")
        
        # Verify user is approved member of same session
        participant = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == form.session_id,
            SessionParticipant.account_id == current_user.id,
            SessionParticipant.status == ParticipantStatusEnum.APPROVED
        ).first()
        
        if not participant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot view this response"
            )
        
        # Decrypt responses
        try:
            encrypted_data = json.loads(form.responses_json)
            
            responses_str = decrypt_field(
                encrypted_data["ciphertext"],
                encrypted_data["iv"],
                encrypted_data["salt"],
                encrypted_data["tag"]
            )
            responses_data = json.loads(responses_str)
            
            return {
                "id": form.id,
                "age_range": form.age_range,
                "fill_type": form.fill_type,
                "free_time_activities": responses_data.get("free_time_activities", []),
                "aesthetic_ranking": responses_data.get("aesthetic_ranking", []),
                "values": responses_data.get("values", []),
                "lifestyle_gap": responses_data.get("lifestyle_gap"),
                "gift_preference": responses_data.get("gift_preference", []),
                "avoid_items": responses_data.get("avoid_items", []),
                "color_material": responses_data.get("color_material", []),
                "seasonal_focus": responses_data.get("seasonal_focus", []),
                "open_thoughts": responses_data.get("open_thoughts"),
                "created_at": form.created_at.isoformat()
            }
        except Exception as e:
            logger.error(f"Error decrypting response: {e}")
            raise HTTPException(status_code=500, detail="Error decrypting response")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get response preview error: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving response")

# ============================================================================
# SEARCH/FILTER RESPONSES
# ============================================================================

@router.get("/session/{session_id}/search", tags=["responses"])
async def search_responses(
    session_id: str,
    token: str,
    activity: str = Query(None),
    aesthetic: str = Query(None),
    value: str = Query(None),
    age_range: str = Query(None),
    db: Session = Depends(get_db)
):
    """
    Search and filter responses by preferences
    
    Can filter by activity, aesthetic, value, or age range.
    Returns responses matching all provided filters.
    """
    try:
        current_user = get_current_user(token, db)
        
        # Verify user is approved member
        participant = db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session_id,
            SessionParticipant.account_id == current_user.id,
            SessionParticipant.status == ParticipantStatusEnum.APPROVED
        ).first()
        
        if not participant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot search responses"
            )
        
        # Get all submitted responses
        forms = db.query(FormResponse).filter(
            FormResponse.session_id == session_id,
            FormResponse.is_submitted == True
        ).all()
        
        # Decrypt and filter
        results = []
        for form in forms:
            try:
                encrypted_data = json.loads(form.responses_json)
                responses_str = decrypt_field(
                    encrypted_data["ciphertext"],
                    encrypted_data["iv"],
                    encrypted_data["salt"],
                    encrypted_data["tag"]
                )
                responses_data = json.loads(responses_str)
                
                # Apply filters
                if age_range and form.age_range != age_range:
                    continue
                
                if activity and activity not in responses_data.get("free_time_activities", []):
                    continue
                
                if aesthetic and aesthetic not in responses_data.get("aesthetic_ranking", []):
                    continue
                
                if value and value not in responses_data.get("values", []):
                    continue
                
                # Matches all filters
                results.append({
                    "id": form.id,
                    "age_range": form.age_range,
                    "activities": responses_data.get("free_time_activities", []),
                    "aesthetics": responses_data.get("aesthetic_ranking", []),
                    "values": responses_data.get("values", [])
                })
            except Exception as e:
                logger.error(f"Error filtering response: {e}")
                continue
        
        return {
            "session_id": session_id,
            "filters": {
                "activity": activity,
                "aesthetic": aesthetic,
                "value": value,
                "age_range": age_range
            },
            "total_matches": len(results),
            "results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Search responses error: {e}")
        raise HTTPException(status_code=500, detail="Error searching responses")