from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mangum import Mangum
from app.core.config import settings
from app.api.routes import incidents, equipment, inventory, predictions, optimization, reports, audit, warehouses, transfers, attachments
from app.core.security import get_current_user
from app.db.session import DatabaseUnavailableError

@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Fail startup clearly if PostgreSQL was selected but cannot be reached.
    # The engine is a process singleton and never falls back to memory.
    if settings.storage_mode == "postgres":
        from app.db.session import get_engine
        get_engine()
    try:
        yield
    finally:
        if settings.storage_mode == "postgres":
            from app.db.session import dispose_engine
            dispose_engine()


app = FastAPI(title=settings.app_name, version="0.2.0", description="DefenSight incident, inventory and transfer API",
              lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(DatabaseUnavailableError)
async def database_unavailable(_request, exc: DatabaseUnavailableError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})

@app.get("/health")
def health():
    if settings.storage_mode == "postgres":
        from app.db.session import get_engine
        try:
            with get_engine().connect() as connection:
                connection.exec_driver_sql("SELECT 1")
        except Exception as exc:
            detail = str(exc) if isinstance(exc, DatabaseUnavailableError) else (
                "PostgreSQL is selected but unavailable. Check database network, TLS and credentials."
            )
            raise HTTPException(503, detail) from None
    return {"status": "ok", "application": settings.app_name, "environment": settings.environment,
            "storage": settings.storage_mode}

api_auth = [Depends(get_current_user)] if settings.auth_required else []
app.include_router(incidents.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(equipment.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(inventory.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(predictions.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(optimization.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(reports.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(audit.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(warehouses.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(transfers.router, prefix=settings.api_v1_prefix, dependencies=api_auth)
app.include_router(attachments.router, prefix=settings.api_v1_prefix, dependencies=api_auth)

# AWS Lambda handler (API Gateway HTTP API payload format 2.0)
handler = Mangum(app)
