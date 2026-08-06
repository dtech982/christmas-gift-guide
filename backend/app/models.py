from sqlalchemy import Column, String, Integer, DateTime, Boolean, Enum, Text, ForeignKey, JSON, LargeBinary, Index, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
import uuid
import enum

Base = declarative_base()

class AccountStatusEnum(str, enum.Enum):
    ACTIVE = "active"
    DELETED = "deleted"
    SUSPENDED = "suspended"

class ParticipantStatusEnum(str, enum.Enum):
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    BANNED = "banned"

class GifteeAssignmentStatusEnum(str, enum.Enum):
    CLAIMED = "claimed"
    VERIFIED = "verified"
    CANCELLED = "cancelled"

class ActivityActionEnum(str, enum.Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    SIGNUP = "signup"
    EMAIL_VERIFIED = "email_verified"
    JOIN_ATTEMPTED = "join_attempted"
    JOIN_APPROVED = "join_approved"
    JOIN_DENIED = "join_denied"
    FILL_FORM = "fill_form"
    EDIT_RESPONSE = "edit_response"
    CLAIM_GIFTEE = "claim_giftee"
    TWOFA_SENT = "twofa_sent"
    TWOFA_VERIFIED = "twofa_verified"
    VIEW_ADDRESS = "view_address"
    UPDATE_ADDRESS = "update_address"
    BAN_MEMBER = "ban_member"
    DELETE_ACCOUNT = "delete_account"

# ============================================================================
# ACCOUNT & AUTHENTICATION
# ============================================================================

class Account(Base):
    __tablename__ = "accounts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    email_hash = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    email_verified = Column(Boolean, default=False)
    account_status = Column(Enum(AccountStatusEnum), default=AccountStatusEnum.ACTIVE)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    sessions_created = relationship("Session", back_populates="organizer", foreign_keys="Session.organizer_id")
    session_participants = relationship("SessionParticipant", back_populates="account")
    form_responses = relationship("FormResponse", back_populates="account")
    sensitive_data = relationship("SensitiveData", back_populates="account", uselist=False)
    
    __table_args__ = (
        Index('ix_accounts_email_hash', 'email_hash'),
        Index('ix_accounts_email', 'email'),
    )

# ============================================================================
# SESSION & PARTICIPANTS
# ============================================================================

class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_code = Column(String(6), unique=True, nullable=False, index=True)
    session_name = Column(String(255), nullable=False)
    organizer_id = Column(String(36), ForeignKey("accounts.id"), nullable=False)
    requires_approval = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    address_deletion_date = Column(DateTime, default=lambda: datetime.utcnow() + timedelta(days=76))
    status = Column(String(20), default="active")
    
    # Relationships
    organizer = relationship("Account", back_populates="sessions_created", foreign_keys=[organizer_id])
    participants = relationship("SessionParticipant", back_populates="session", cascade="all, delete-orphan")
    form_responses = relationship("FormResponse", back_populates="session", cascade="all, delete-orphan")
    giftee_assignments = relationship("GifteeAssignment", back_populates="session", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_sessions_code', 'session_code'),
        Index('ix_sessions_organizer', 'organizer_id'),
    )

class SessionParticipant(Base):
    __tablename__ = "session_participants"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False)
    account_id = Column(String(36), ForeignKey("accounts.id"), nullable=False)
    status = Column(Enum(ParticipantStatusEnum), default=ParticipantStatusEnum.PENDING_APPROVAL)
    joined_at = Column(DateTime, default=datetime.utcnow)
    approved_at = Column(DateTime, nullable=True)
    approved_by = Column(String(36), ForeignKey("accounts.id"), nullable=True)
    
    # Relationships
    session = relationship("Session", back_populates="participants")
    account = relationship("Account", back_populates="session_participants")
    
    __table_args__ = (
        Index('ix_session_participants_session_account', 'session_id', 'account_id'),
    )

# ============================================================================
# QUESTIONNAIRE & RESPONSES
# ============================================================================

class FormResponse(Base):
    __tablename__ = "form_responses"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id = Column(String(36), ForeignKey("accounts.id"), nullable=False)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False)
    fill_type = Column(String(20), nullable=False)
    name_hash = Column(String(255), nullable=False)
    age_range = Column(String(20), nullable=False)
    
    # Encrypted questionnaire responses (JSONB)
    responses_json = Column(Text, nullable=False)
    
    is_submitted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    account = relationship("Account", back_populates="form_responses")
    session = relationship("Session", back_populates="form_responses")
    
    __table_args__ = (
        Index('ix_form_responses_session_account', 'session_id', 'account_id'),
    )

# ============================================================================
# SENSITIVE DATA (ENCRYPTED)
# ============================================================================

class SensitiveData(Base):
    __tablename__ = "sensitive_data"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id = Column(String(36), ForeignKey("accounts.id"), unique=True, nullable=False)
    
    # Encrypted email
    encrypted_email = Column(LargeBinary, nullable=False)
    email_iv = Column(LargeBinary, nullable=False)
    email_salt = Column(LargeBinary, nullable=False)
    email_tag = Column(LargeBinary, nullable=False)
    
    # Encrypted shipping address
    encrypted_address = Column(LargeBinary, nullable=False)
    address_iv = Column(LargeBinary, nullable=False)
    address_salt = Column(LargeBinary, nullable=False)
    address_tag = Column(LargeBinary, nullable=False)
    
    # Metadata
    key_version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    scheduled_deletion_at = Column(DateTime, nullable=True)
    is_deleted = Column(Boolean, default=False)
    
    # Relationships
    account = relationship("Account", back_populates="sensitive_data")

# ============================================================================
# GIFTEE ASSIGNMENT & 2FA
# ============================================================================

class GifteeAssignment(Base):
    __tablename__ = "giftee_assignments"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False)
    giver_account_id = Column(String(36), ForeignKey("accounts.id"), nullable=False)
    recipient_account_id = Column(String(36), ForeignKey("accounts.id"), nullable=False)
    claimed_at = Column(DateTime, default=datetime.utcnow)
    twofa_verified_at = Column(DateTime, nullable=True)
    status = Column(Enum(GifteeAssignmentStatusEnum), default=GifteeAssignmentStatusEnum.CLAIMED)
    
    # Relationships
    session = relationship("Session", back_populates="giftee_assignments")
    
    __table_args__ = (
        Index('ix_giftee_assignments_session_giver', 'session_id', 'giver_account_id'),
    )

class TwoFAToken(Base):
    __tablename__ = "twofa_tokens"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    giftee_assignment_id = Column(String(36), ForeignKey("giftee_assignments.id"), nullable=False)
    giver_account_id = Column(String(36), ForeignKey("accounts.id"), nullable=False)
    token = Column(String(255), unique=True, nullable=False, index=True)
    issued_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, default=lambda: datetime.utcnow() + timedelta(minutes=15))
    used = Column(Boolean, default=False)
    used_at = Column(DateTime, nullable=True)

# ============================================================================
# AUDIT LOGGING
# ============================================================================

class AddressAccessLog(Base):
    __tablename__ = "address_access_logs"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    giftee_assignment_id = Column(String(36), ForeignKey("giftee_assignments.id"), nullable=True)
    giver_email_hash = Column(String(255), nullable=False)
    recipient_email_hash = Column(String(255), nullable=False)
    action = Column(String(50), nullable=False)
    ip_hash = Column(String(255), nullable=False)
    user_agent_hash = Column(String(255), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('ix_address_access_logs_timestamp', 'timestamp'),
    )

class ActivityLog(Base):
    __tablename__ = "activity_logs"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id = Column(String(36), ForeignKey("accounts.id"), nullable=True)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=True)
    action = Column(Enum(ActivityActionEnum), nullable=False)
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(String(36), nullable=True)
    details = Column(JSON, nullable=True)
    ip_hash = Column(String(255), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('ix_activity_logs_account', 'account_id'),
        Index('ix_activity_logs_timestamp', 'timestamp'),
    )

class ScheduledDeletion(Base):
    __tablename__ = "scheduled_deletions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=True)
    deletion_type = Column(String(50), nullable=False)
    scheduled_at = Column(DateTime, nullable=False)
    executed_at = Column(DateTime, nullable=True)
    status = Column(String(20), default="scheduled")
    warning_sent_at = Column(DateTime, nullable=True)
    deleted_record_count = Column(Integer, default=0)

# ============================================================================
# FAILED LOGIN & RATE LIMITING
# ============================================================================

class FailedLoginAttempt(Base):
    __tablename__ = "failed_login_attempts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), nullable=False, index=True)
    ip_address_hash = Column(String(255), nullable=False)
    attempted_at = Column(DateTime, default=datetime.utcnow)

class FailedJoinAttempt(Base):
    __tablename__ = "failed_join_attempts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_code = Column(String(6), nullable=False, index=True)
    attempted_email = Column(String(255), nullable=True)
    ip_address_hash = Column(String(255), nullable=False)
    reason = Column(String(50), nullable=False)
    attempted_at = Column(DateTime, default=datetime.utcnow)