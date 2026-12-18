from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

_engine = None
_session_factory = None


class DatabaseUnavailableError(RuntimeError):
    """Raised when PostgreSQL mode cannot establish a database connection."""


def get_engine():
    global _engine
    if _engine is None:
        if not settings.database_url:
            raise DatabaseUnavailableError("DATABASE_URL is required when STORAGE_MODE=postgres.")
        try:
            url = settings.database_url
            if url.startswith("postgresql://"):
                url = "postgresql+psycopg://" + url.removeprefix("postgresql://")
            _engine = create_engine(
                url,
                pool_pre_ping=True,
                pool_size=settings.db_pool_size,
                max_overflow=settings.db_max_overflow,
                pool_timeout=settings.db_pool_timeout,
                pool_recycle=settings.db_pool_recycle,
                hide_parameters=True,
            )
            with _engine.connect() as connection:
                connection.exec_driver_sql("SELECT 1")
        except (SQLAlchemyError, OSError) as exc:
            _engine = None
            # Driver exceptions can include connection URLs; never echo them to
            # API responses or logs. Preserve a useful failure category only.
            reason = type(exc).__name__
            raise DatabaseUnavailableError(
                "PostgreSQL is selected but unavailable "
                f"({reason}). Check the database host, network/security group, "
                "credentials, TLS settings and database status."
            ) from None
    return _engine


def get_session_factory():
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False, class_=Session)
    return _session_factory


@contextmanager
def session_scope():
    """Yield a session and guarantee rollback on errors and close on every path."""
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def reset_engine_for_tests():
    dispose_engine()


def dispose_engine():
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None
