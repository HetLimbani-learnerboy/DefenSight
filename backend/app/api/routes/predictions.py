from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.models.schemas import DecisionInput
from app.services.logic import maintenance_prediction, shortage_prediction
from app.repositories.store import add_audit

router = APIRouter(prefix="/predictions", tags=["AI Predictions"])

class MaintenanceInput(BaseModel):
    equipment_id: str
    health_score: float = Field(ge=0, le=100)
    operating_hours: float = Field(ge=0)

class ShortageInput(DecisionInput):
    current_stock: int = Field(ge=0)
    average_daily_use: float = Field(ge=0)
    lead_time_days: int = Field(ge=0)
    minimum_stock: int = Field(ge=0)

@router.post("/maintenance")
def predict_maintenance(payload: MaintenanceInput):
    result = maintenance_prediction(payload.health_score, payload.operating_hours)
    add_audit("prediction.maintenance", "equipment", payload.equipment_id, str(result))
    return {"equipment_id": payload.equipment_id, **result}

@router.post("/shortage")
def predict_shortage(payload: ShortageInput):
    try:
        result = shortage_prediction(
            payload.current_stock, payload.average_daily_use, payload.lead_time_days, payload.minimum_stock
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    add_audit("prediction.shortage", "inventory", payload.item_name, str(result))
    return {"item_name": payload.item_name, **result}
