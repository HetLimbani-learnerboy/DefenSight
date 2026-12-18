from collections.abc import Generator
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.core.config import settings
from app.db.session import get_session_factory


def get_db() -> Generator[Session, None, None]:
    if settings.storage_mode != "postgres":
        raise HTTPException(503, "This endpoint requires STORAGE_MODE=postgres.")
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
