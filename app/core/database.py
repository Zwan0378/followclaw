from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings


# --- Engine ---
# pool_pre_ping=True — drops stale connections before using them.
# Prevents "server closed the connection unexpectedly" on long-idle local dev.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,          # max persistent connections (fine for local + MVP)
    max_overflow=10,      # extra connections allowed under burst load
    echo=settings.APP_ENV == "local",  # logs all SQL in local, silent in prod
)


# --- Session factory ---
# autocommit=False  — we control transactions explicitly
# autoflush=False   — prevents surprise flushes mid-request before we're ready
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


# --- Base class for all ORM models ---
# Every model file does: from app.core.database import Base
class Base(DeclarativeBase):
    pass


# --- Connectivity check ---
# Called once on app startup in main.py to fail fast if DB is unreachable
def verify_database_connection() -> None:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"[DB] Connected to PostgreSQL ✓")
    except Exception as e:
        raise RuntimeError(f"[DB] Cannot connect to database: {e}")
    


# Now create the table directly for local dev — no Alembic needed yet:
# app/core/database.py — add one helper at the bottom of the file you already created:
    # Add this at the bottom of database.py
def create_all_tables() -> None:
    """
    Creates all tables defined in models/.
    Only used locally — production uses Alembic migrations.
    """
    from app.models import User  # noqa: F401 — import triggers model registration
    Base.metadata.create_all(bind=engine)
    print("[DB] Tables created ✓")