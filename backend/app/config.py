from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    ENV: str = os.getenv("ENV", "development")
    APP_NAME: str = "Christmas Gift Guide API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = ENV == "development"
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://user:password@localhost:5432/christmas_gift_guide"
    )
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-this-in-production")
    ENCRYPTION_KEY: str = os.getenv("ENCRYPTION_KEY", "")
    HMAC_SECRET: str = os.getenv("HMAC_SECRET", "change-this-in-production")
    
    # JWT
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Email (SendGrid)
    SENDGRID_API_KEY: str = os.getenv("SENDGRID_API_KEY", "")
    SENDGRID_FROM_EMAIL: str = os.getenv("SENDGRID_FROM_EMAIL", "noreply@gifts.dmitriyfilimonov.com")
    SENDGRID_FROM_NAME: str = "Christmas Gift Guide"
    
    # Frontend
    FRONTEND_URL: str = os.getenv(
        "FRONTEND_URL",
        "https://gifts.dmitriyfilimonov.com"
    )
    FRONTEND_DEV_URL: str = "http://localhost:3000"
    
    # CORS
    CORS_ORIGINS: list = [
        "https://dmitriyfilimonov.com",
        "https://gifts.dmitriyfilimonov.com",
        "https://www.dmitriyfilimonov.com",
        "http://localhost:3000",
        "http://localhost:5173",
    ]
    
    # Rate limiting
    MAX_LOGIN_ATTEMPTS: int = 5
    LOGIN_ATTEMPT_WINDOW_MINUTES: int = 15
    MAX_JOIN_ATTEMPTS: int = 10
    JOIN_ATTEMPT_WINDOW_MINUTES: int = 5
    
    # Session/Gift guide settings
    SESSION_CODE_LENGTH: int = 6
    EMAIL_VERIFICATION_EXPIRE_HOURS: int = 1
    TWOFA_TOKEN_EXPIRE_MINUTES: int = 15
    SESSION_APPROVAL_REQUIRED: bool = True
    
    # Data retention
    ADDRESS_DELETION_DATE: str = "2025-01-15"
    ADDRESS_DELETION_WARNING_DATE: str = "2025-01-10"
    AUDIT_LOG_RETENTION_DAYS: int = 90
    SESSION_HARD_DELETE_DAYS: int = 365
    
    # Feature flags
    ENABLE_EMAIL_NOTIFICATIONS: bool = True
    ENABLE_ORGANIZER_NOTIFICATIONS: bool = True
    ENABLE_SUSPICIOUS_ACTIVITY_ALERTS: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()

# Validate critical settings
def validate_settings():
    """Validate that required settings are configured"""
    errors = []
    
    if not settings.ENCRYPTION_KEY or len(settings.ENCRYPTION_KEY) != 64:
        errors.append("ENCRYPTION_KEY must be set and be 64 hex characters")
    
    if settings.ENV == "production" and not settings.SENDGRID_API_KEY:
        errors.append("SENDGRID_API_KEY must be set in production")
    
    if settings.ENV == "production" and settings.SECRET_KEY == "change-this-in-production":
        errors.append("SECRET_KEY must be changed in production")
    
    if errors:
        raise ValueError(f"Configuration errors:\n" + "\n".join(errors))

if settings.ENV == "production":
    validate_settings()