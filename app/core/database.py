from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings


# --- Engine ---
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    echo=settings.APP_ENV == "local",
)


# --- Session factory ---
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


# --- Base class for all ORM models ---
class Base(DeclarativeBase):
    pass


# --- Connectivity check ---
def verify_database_connection() -> None:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"[DB] Connected to PostgreSQL ✓")
    except Exception as e:
        raise RuntimeError(f"[DB] Cannot connect to database: {e}")


def create_all_tables() -> None:
    """
    Creates all tables defined in feature modules.
    Only used locally — production uses Alembic migrations.

    We import each feature module's models here so SQLAlchemy registers
    them on Base.metadata before create_all() runs. Order doesn't matter
    for table creation (Postgres defers FK checks to commit), but matters
    for SQLAlchemy's mapper config — string back_populates references
    need both sides imported.
    """
    # noqa: F401 — these imports are intentionally side-effect-only
    from app.doctor.models     import User, PasswordResetToken                   # noqa: F401
    from app.patient.models    import Patient                                     # noqa: F401
    from app.message.models    import Conversation, Message, MessageLog           # noqa: F401
    from app.invitation.models import Invitation                                  # noqa: F401

    Base.metadata.create_all(bind=engine)
    print("[DB] Tables created ✓")
