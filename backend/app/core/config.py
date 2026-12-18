from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "DefenSight API"
    environment: str = "local"
    storage_mode: str = "memory"
    aws_region: str = "ap-south-1"
    incidents_table: str = "defensight-incidents"
    equipment_table: str = "defensight-equipment"
    inventory_table: str = "defensight-inventory"
    audit_table: str = "defensight-audit"
    attachments_bucket: str = ""
    frontend_origin: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
