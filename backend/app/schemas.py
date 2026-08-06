from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime

# ============================================================================
# AUTH SCHEMAS
# ============================================================================

class SignUpRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=12)
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        from app.utils.security import validate_password_strength
        is_valid, message = validate_password_strength(v)
        if not is_valid:
            raise ValueError(message)
        return v

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class EmailVerificationRequest(BaseModel):
    token: str

class VerifyEmailResponse(BaseModel):
    message: str
    email: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class AuthUser(BaseModel):
    id: str
    email: str
    email_verified: bool

# ============================================================================
# SESSION SCHEMAS
# ============================================================================

class CreateSessionRequest(BaseModel):
    session_name: str = Field(..., min_length=1, max_length=255)
    requires_approval: bool = True

class CreateSessionResponse(BaseModel):
    session_id: str
    session_code: str
    session_name: str
    message: str

class JoinSessionRequest(BaseModel):
    session_code: str = Field(..., min_length=6, max_length=6)

class JoinSessionResponse(BaseModel):
    message: str
    requires_approval: bool
    session_name: str

class SessionInfo(BaseModel):
    id: str
    session_code: str
    session_name: str
    organizer_id: str
    requires_approval: bool
    created_at: datetime
    status: str
    
    class Config:
        from_attributes = True

class SessionParticipantInfo(BaseModel):
    account_id: str
    status: str
    joined_at: datetime
    approved_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

# ============================================================================
# QUESTIONNAIRE SCHEMAS
# ============================================================================

class QuestionnaireSubmitRequest(BaseModel):
    session_id: str
    fill_type: str
    name: str = Field(..., min_length=1, max_length=100)
    age_range: str
    shipping_address: str = Field(..., min_length=5, max_length=500)
    
    free_time_activities: List[str] = []
    aesthetic_ranking: List[str] = []
    values: List[str] = []
    lifestyle_gap: Optional[str] = None
    gift_preference: List[str] = []
    avoid_items: List[str] = []
    avoid_text: Optional[str] = None
    color_material: List[str] = []
    seasonal_focus: List[str] = []
    open_thoughts: Optional[str] = None

class QuestionnaireResponse(BaseModel):
    id: str
    session_id: str
    fill_type: str
    age_range: str
    is_submitted: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ResponseBrowseItem(BaseModel):
    id: str
    age_range: str
    free_time_activities: List[str]
    aesthetic_ranking: List[str]
    values: List[str]
    lifestyle_gap: Optional[str]
    gift_preference: List[str]
    avoid_items: List[str]
    color_material: List[str]
    seasonal_focus: List[str]
    open_thoughts: Optional[str]
    created_at: datetime

# ============================================================================
# GIFTEE SELECTION & 2FA SCHEMAS
# ============================================================================

class ClaimGifteeRequest(BaseModel):
    session_id: str
    recipient_account_id: str

class ClaimGifteeResponse(BaseModel):
    message: str
    assignment_id: str
    verification_email_sent: bool
    twofa_token_sent: bool

class Verify2FARequest(BaseModel):
    token: str

class Verify2FAResponse(BaseModel):
    message: str
    assignment_id: str
    recipient_name: str
    recipient_age_range: str
    shipping_address: str
    verified_at: datetime

class AddressViewResponse(BaseModel):
    recipient_name: str
    recipient_age_range: str
    shipping_address: str
    verified_at: datetime

# ============================================================================
# ORGANIZER DASHBOARD SCHEMAS
# ============================================================================

class PendingMemberApproval(BaseModel):
    account_id: str
    email: str
    joined_at: datetime
    
    class Config:
        from_attributes = True

class ApproveMemberRequest(BaseModel):
    account_id: str
    approve: bool
    reason: Optional[str] = None

class BanMemberRequest(BaseModel):
    account_id: str
    reason: Optional[str] = None

class SessionMemberInfo(BaseModel):
    account_id: str
    email: str
    status: str
    joined_at: datetime
    approved_at: Optional[datetime]
    giftee_claims: int = 0

class SessionOverview(BaseModel):
    session_id: str
    session_code: str
    session_name: str
    total_members: int
    pending_approvals: int
    verified_assignments: int
    created_at: datetime
    expires_at: Optional[datetime]
    address_deletion_date: datetime

# ============================================================================
# ACTIVITY & AUDIT SCHEMAS
# ============================================================================

class ActivityLogEntry(BaseModel):
    id: str
    action: str
    resource_type: Optional[str]
    timestamp: datetime
    
    class Config:
        from_attributes = True

# ============================================================================
# ERROR SCHEMAS
# ============================================================================

class ErrorResponse(BaseModel):
    detail: str
    status_code: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ValidationErrorResponse(BaseModel):
    detail: List[Dict[str, Any]]
    status_code: int = 422

# ============================================================================
# EMAIL SCHEMAS (Internal)
# ============================================================================

class EmailVerificationEmail(BaseModel):
    to: str
    subject: str = "Verify Your Email – Christmas Gift Guide"
    verification_link: str

class TwoFAEmail(BaseModel):
    to: str
    subject: str = "Confirm Your Gift Assignment – Christmas Gift Guide"
    twofa_link: str
    recipient_name: str

class MemberApprovalEmail(BaseModel):
    to: str
    subject: str = "You've Been Approved – Christmas Gift Guide"
    session_name: str
    login_link: str

class MemberDenialEmail(BaseModel):
    to: str
    subject: str = "Access Denied – Christmas Gift Guide"
    session_name: str
    reason: Optional[str] = None

class AddressDeletionWarningEmail(BaseModel):
    to: str
    subject: str = "Reminder: Addresses Delete on January 15 – Christmas Gift Guide"
    deletion_date: str