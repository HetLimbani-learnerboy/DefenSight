from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import settings
from app.db.base import Base
from app.db.migration_safety import include_autogenerate_object
from app import models  # noqa: F401 - registers all mapped classes

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
target_metadata = Base.metadata
application_table_names = frozenset(target_metadata.tables)


def include_name(name, type_, parent_names):
    return include_autogenerate_object(name, type_, application_table_names)


def include_object(obj, name, type_, reflected, compare_to):
    return include_autogenerate_object(name, type_, application_table_names)


def run_migrations_offline():
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True,
                  dialect_opts={"paramstyle": "named"}, compare_type=True, compare_server_default=True,
                  include_schemas=False, include_name=include_name, include_object=include_object)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = create_engine(settings.database_url, poolclass=pool.NullPool, pool_pre_ping=True,
                                hide_parameters=True, future=True)
    try:
        with connectable.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata, compare_type=True,
                              compare_server_default=True, include_schemas=False, include_name=include_name,
                              include_object=include_object)
            with context.begin_transaction():
                context.run_migrations()
    except Exception as exc:
        raise RuntimeError(
            "Unable to run migrations against PostgreSQL. Check database target, TLS, permissions and migration state "
            f"({type(exc).__name__})."
        ) from None
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
