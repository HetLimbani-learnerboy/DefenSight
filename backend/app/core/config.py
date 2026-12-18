"""Validated application settings loaded from the backend .env and process env."""

from pathlib import Path
from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = Field(default="DefenSight API", validation_alias="APP_NAME")
    environment: str = Field(default="local", validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT"))
    debug: bool = Field(default=False, validation_alias="DEBUG")
    api_v1_prefix: str = Field(default="/api", validation_alias="API_V1_PREFIX")
    storage_mode: str = Field(default="postgres", validation_alias="STORAGE_MODE")
    database_url: str = Field(default="", validation_alias="DATABASE_URL", repr=False)
    db_host: str = Field(default="", validation_alias="DB_HOST")
    db_port: int = Field(default=5432, validation_alias="DB_PORT")
    db_name: str = Field(default="", validation_alias="DB_NAME")
    db_user: str = Field(default="", validation_alias="DB_USER")
    db_password: str = Field(default="", validation_alias="DB_PASSWORD", repr=False)
    db_pool_size: int = Field(default=5, ge=1, validation_alias="DB_POOL_SIZE")
    db_max_overflow: int = Field(default=5, ge=0, validation_alias="DB_MAX_OVERFLOW")
    db_pool_timeout: int = Field(default=30, ge=1, validation_alias="DB_POOL_TIMEOUT")
    db_pool_recycle: int = Field(default=1800, ge=1, validation_alias="DB_POOL_RECYCLE")
    aws_region: str = Field(default="ap-south-1", validation_alias="AWS_REGION")
    s3_bucket_name: str = Field(default="", validation_alias=AliasChoices("S3_BUCKET_NAME", "ATTACHMENTS_BUCKET"))
    frontend_origin: str = Field(default="http://localhost:5173", validation_alias="FRONTEND_ORIGIN")
    cors_origins: str = Field(default="", validation_alias="CORS_ORIGINS")
    cognito_region: str = Field(default="", validation_alias="COGNITO_REGION")
    cognito_user_pool_id: str = Field(default="", validation_alias="COGNITO_USER_POOL_ID")
    cognito_app_client_id: str = Field(default="", validation_alias=AliasChoices("COGNITO_CLIENT_ID", "COGNITO_APP_CLIENT_ID"))
    jwt_issuer: str = Field(default="", validation_alias="JWT_ISSUER")
    jwt_audience: str = Field(default="", validation_alias="JWT_AUDIENCE")
    local_auth_enabled: bool = Field(default=False, validation_alias="LOCAL_AUTH_ENABLED")
    auth_required: bool = Field(default=False, validation_alias="AUTH_REQUIRED")

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
        extra="ignore",
    )

    @field_validator("storage_mode")
    @classmethod
    def valid_storage_mode(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"postgres", "memory"}:
            raise ValueError("STORAGE_MODE must be 'postgres' or 'memory'. DynamoDB is not a business-record store.")
        return normalized

    @model_validator(mode="after")
    def validate_configuration(self):
        if self.storage_mode == "postgres":
            if not self.database_url and all((self.db_host, self.db_name, self.db_user, self.db_password)):
                query = {"sslmode": "require"} if not _is_local_host(self.db_host) else {}
                self.database_url = URL.create(
                    "postgresql+psycopg",
                    username=self.db_user,
                    password=self.db_password,
                    host=self.db_host,
                    port=self.db_port,
                    database=self.db_name,
                    query=query,
                ).render_as_string(hide_password=False)
            if not self.database_url:
                raise ValueError("Set DATABASE_URL or DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD when STORAGE_MODE=postgres.")
            if not self.database_url.startswith(("postgresql+psycopg://", "postgresql://")):
                raise ValueError("DATABASE_URL must use PostgreSQL (postgresql+psycopg://...).")
            # Require TLS for remote hosts unless the URL explicitly configures it.
            parsed = make_url(self.database_url)
            if parsed.host and not _is_local_host(parsed.host) and parsed.query.get("sslmode") not in ("require", "verify-ca", "verify-full"):
                self.database_url = parsed.update_query_dict({"sslmode": "require"}).render_as_string(hide_password=False)
        if min(self.db_pool_size, self.db_pool_timeout, self.db_pool_recycle) < 1 or self.db_max_overflow < 0:
            raise ValueError("Database pool settings must be positive (max overflow may be zero).")
        env = self.environment.lower()
        if env not in {"local", "development", "test"} and self.local_auth_enabled:
            raise ValueError("LOCAL_AUTH_ENABLED must be false outside local development and tests.")
        if env not in {"local", "development", "test"} and not self.auth_required:
            raise ValueError("AUTH_REQUIRED must be true outside local development and tests.")
        if self.auth_required and not (self.cognito_region and self.cognito_user_pool_id and self.cognito_app_client_id):
            raise ValueError("AUTH_REQUIRED needs COGNITO_REGION, COGNITO_USER_POOL_ID and COGNITO_CLIENT_ID.")
        if env not in {"local", "development", "test"} and self.storage_mode != "postgres":
            raise ValueError("PostgreSQL must be the business-record store outside local development and tests.")
        return self

    @property
    def attachments_bucket(self) -> str:
        """Compatibility alias for the original route/service setting name."""
        return self.s3_bucket_name

    @property
    def allowed_origins(self) -> list[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        if self.frontend_origin and self.frontend_origin not in origins:
            origins.append(self.frontend_origin)
        for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
            if origin not in origins and self.environment.lower() in {"local", "development", "test"}:
                origins.append(origin)
        return origins


def _is_local_host(host: str) -> bool:
    return host.lower() in {"localhost", "127.0.0.1", "::1"}


settings = Settings()
