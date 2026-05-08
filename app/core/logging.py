"""
Centralized logger configuration.

Called once at app startup from main.py's lifespan. Sets formatting,
levels, and any handlers (stdout for now, file/Sentry can be added
later without touching individual modules).

Use it from any module:

    import logging
    log = logging.getLogger(__name__)
    log.info("Something happened")
"""

import logging
import sys

from app.core.config import settings


def configure_logging() -> None:
    """
    Configures the root logger. Idempotent — safe to call multiple
    times; basicConfig() only takes effect on the first call.
    """
    level = logging.DEBUG if settings.APP_ENV == "local" else logging.INFO

    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )

    # Quiet down noisy third-party loggers in local dev.
    # SQLAlchemy's INFO logs every query; we only want our own logs.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.INFO)
