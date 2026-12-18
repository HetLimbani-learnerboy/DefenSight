"""Safe, read-only PostgreSQL connectivity and application-table preflight."""

from sqlalchemy import inspect, text
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.core.config import BACKEND_DIR, settings
from app.db.models import Base
from app.db.session import get_engine


def check_connection() -> None:
    if settings.storage_mode != "postgres":
        raise SystemExit("STORAGE_MODE must be postgres for this check.")
    engine = get_engine()
    with engine.connect() as connection:
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        inspector = inspect(connection)
        schema_tables = set(inspector.get_table_names())
        application_tables = set(Base.metadata.tables)
        existing_application_tables = schema_tables & application_tables
        other_tables = schema_tables - application_tables - {"alembic_version"}
        installed_extensions = set(connection.scalars(text(
            "SELECT extname FROM pg_extension WHERE extname IN ('postgis', 'pgcrypto')"
        )))
        pgcrypto_available = connection.scalar(text(
            "SELECT EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = 'pgcrypto')"
        ))
        can_create_extensions = connection.scalar(text(
            "SELECT has_database_privilege(current_user, current_database(), 'CREATE')"
        ))
        revisions = []
        if "alembic_version" in schema_tables:
            revisions = list(connection.scalars(text("SELECT version_num FROM alembic_version")))

    if len(revisions) > 1:
        raise SystemExit("STOP: multiple Alembic revisions are recorded; inspect migration history before upgrading.")
    revision = revisions[0] if revisions else None
    if revision is not None:
        alembic_config = Config(str(BACKEND_DIR / "alembic.ini"))
        known_revision = ScriptDirectory.from_config(alembic_config).get_revision(revision)
        if known_revision is None:
            raise SystemExit("STOP: the database records an unknown Alembic revision; inspect it before upgrading.")

    print("PostgreSQL connection: OK")
    print(f"Existing DefenSight application tables: {len(existing_application_tables)} of {len(application_tables)}")
    print(
        "Application table names: "
        + (", ".join(sorted(existing_application_tables)) if existing_application_tables else "none")
    )
    print(f"Other schema tables preserved and ignored: {len(other_tables)}")
    print(f"PostGIS enabled: {'yes' if 'postgis' in installed_extensions else 'no'}")
    print(f"pgcrypto enabled: {'yes' if 'pgcrypto' in installed_extensions else 'no'}")
    print(f"pgcrypto available to install: {'yes' if pgcrypto_available else 'no'}")
    print(f"Database role can create extensions if needed: {'yes' if can_create_extensions else 'no'}")
    print(f"Alembic revision: {revision or 'not initialized'}")
    if existing_application_tables and revision is None:
        raise SystemExit(
            "STOP: DefenSight application tables exist without Alembic history. "
            "Inspect the target before any migration."
        )


if __name__ == "__main__":
    check_connection()
