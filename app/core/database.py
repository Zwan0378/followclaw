from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings


engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    echo=settings.APP_ENV == "local",
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


def verify_database_connection() -> None:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[DB] Connected to PostgreSQL ✓")
    except Exception as e:
        raise RuntimeError(f"[DB] Cannot connect to database: {e}")


def create_all_tables() -> None:
    """
    Auto-create all tables from ORM models.
    Used in local/docker dev — production uses Alembic migrations.
    """
    from app.doctor.models     import User, PasswordResetToken          # noqa: F401
    from app.patient.models    import Patient                            # noqa: F401
    from app.message.models    import Conversation, Message, MessageLog  # noqa: F401
    from app.invitation.models import Invitation                         # noqa: F401

    Base.metadata.create_all(bind=engine)
    print("[DB] Tables created ✓")
