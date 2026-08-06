from dotenv import load_dotenv
import os

# Load .env file
load_dotenv()

from sqlalchemy import create_engine, pool, event
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
import logging

logger = logging.getLogger(__name__)

# Database URL from environment
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://user:password@localhost:5432/christmas_gift_guide"
)

# Convert postgres:// to postgresql:// for SQLAlchemy 2.0+
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Create engine with connection pooling
if os.getenv("ENV") == "production":
    # Production: Vercel serverless
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        poolclass=pool.NullPool,
        connect_args={
            "connect_timeout": 10,
            "application_name": "christmas_gift_guide_api"
        }
    )
else:
    # Development: Local testing
    engine = create_engine(
        DATABASE_URL,
        echo=True,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
        pool_recycle=3600,
    )

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)

def get_db() -> Generator[Session, None, None]:
    """Dependency for FastAPI to get database session"""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def init_db():
    """Initialize database (create all tables)"""
    from app.models import Base
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")

def check_db_connection():
    """Check if database is accessible"""
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False