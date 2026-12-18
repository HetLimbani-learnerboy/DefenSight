from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from app.core.config import settings
from app.api.routes import incidents, equipment, inventory, predictions, optimization, reports, audit

app = FastAPI(title=settings.app_name, version="0.1.0", description="DefenSight starter API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok", "application": "DefenSight", "environment": settings.environment}

app.include_router(incidents.router, prefix="/api")
app.include_router(equipment.router, prefix="/api")
app.include_router(inventory.router, prefix="/api")
app.include_router(predictions.router, prefix="/api")
app.include_router(optimization.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(audit.router, prefix="/api")

# AWS Lambda handler (API Gateway HTTP API payload format 2.0)
handler = Mangum(app)
