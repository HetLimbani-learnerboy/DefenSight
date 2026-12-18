from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field, TypeAdapter, field_validator
from typing import Annotated
from uuid import UUID
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.core.config import settings
from app.db.models import Equipment, InventoryBalance, InventoryItem, MaintenancePrediction, ShortageCalculation, AuditEvent
from app.db.session import get_session_factory
from app.core.security import require_roles
from app.models.schemas import DecisionInput
from app.services.logic import maintenance_prediction, shortage_prediction
from app.repositories.store import add_audit, _inventory_json

router = APIRouter(prefix="/predictions", tags=["AI Predictions"])

class MaintenanceInput(BaseModel):
    equipment_id: str
    health_score: float = Field(ge=0, le=100)
    operating_hours: float = Field(ge=0)

_saved_rate = TypeAdapter(Annotated[Decimal, Field(max_digits=14, decimal_places=3)])


class ShortageInput(DecisionInput):
    current_stock: int = Field(ge=0)
    average_daily_use: Decimal = Field(ge=0)
    lead_time_days: int = Field(ge=0)
    minimum_stock: int = Field(ge=0)
    incident_id: UUID | None = None
    warehouse_id: UUID | None = None
    item_id: UUID | None = None

    @field_validator("average_daily_use")
    @classmethod
    def validate_rate(cls, rate: Decimal) -> Decimal:
        if settings.storage_mode == "postgres":
            return _saved_rate.validate_python(rate)
        # Bound exponents before converting a decimal string to an exact fraction.
        if rate and not -324 <= rate.adjusted() <= 308:
            raise ValueError("Daily use is outside the supported numeric range.")
        return rate or Decimal(0)


@router.post("/maintenance")
def predict_maintenance(payload: MaintenanceInput, _user=Depends(require_roles("ADMINISTRATOR", "MAINTENANCE_OFFICER"))):
    result = maintenance_prediction(payload.health_score, payload.operating_hours)
    if settings.storage_mode != "postgres":
        add_audit("prediction.maintenance", "equipment", payload.equipment_id, str(result), _user.id if _user else None)
    if settings.storage_mode == "postgres":
        try: equipment_id = UUID(payload.equipment_id)
        except ValueError: raise HTTPException(404, "Equipment not found")
        with get_session_factory().begin() as db:
            equipment = db.get(Equipment, equipment_id)
            if not equipment: raise HTTPException(404, "Equipment not found")
            db.add(MaintenancePrediction(equipment_id=equipment_id, risk_score=Decimal(str(result["risk_score"])),
                    risk_level=result["risk_level"].upper(), predicted_for=datetime.now(timezone.utc),
                    model_name="demo-rule", model_version="1", explanation={"text": result["explanation"],
                    "health_score": payload.health_score, "operating_hours": payload.operating_hours}))
            db.add(AuditEvent(actor_id=_user.id if _user else None, action="prediction.maintenance", entity_type="equipment", entity_id=payload.equipment_id,
                              after_data=result))
    return {"equipment_id": payload.equipment_id, **result}

@router.post("/shortage")
def predict_shortage(payload: ShortageInput, _user=Depends(require_roles("ADMINISTRATOR", "LOGISTICS_OFFICER"))):
    try:
        result = shortage_prediction(
            payload.current_stock, payload.average_daily_use, payload.lead_time_days, payload.minimum_stock
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if settings.storage_mode != "postgres":
        add_audit("prediction.shortage", "inventory", payload.item_name, str(result), _user.id if _user else None)
    if settings.storage_mode == "postgres":
        with get_session_factory().begin() as db:
            item = db.get(InventoryItem, payload.item_id) if payload.item_id else db.scalar(
                select(InventoryItem).where(InventoryItem.name.ilike(payload.item_name.strip())))
            if not item: raise HTTPException(422, "Shortage history requires a saved inventory item.")
            balance_query = select(InventoryBalance).options(selectinload(InventoryBalance.batches),
                        selectinload(InventoryBalance.warehouse), selectinload(InventoryBalance.item)).where(InventoryBalance.item_id == item.id)
            if payload.warehouse_id:
                balance_query = balance_query.where(InventoryBalance.warehouse_id == payload.warehouse_id)
            balances = db.scalars(balance_query.order_by(InventoryBalance.updated_at.desc())).all()
            matching_balances = [row for row in balances if _inventory_json(row)["quantity"] == payload.current_stock]
            if not payload.warehouse_id and len(matching_balances) > 1:
                raise HTTPException(422, "More than one warehouse matches this stock; pass warehouse_id to save an unambiguous calculation.")
            balance = matching_balances[0] if matching_balances else None
            if not balance:
                raise HTTPException(422, "Shortage history requires a matching saved warehouse balance.")
            if balance.minimum_reserve != payload.minimum_stock:
                raise HTTPException(409, "The supplied reserve differs from the current saved balance; refresh and retry.")
            target = Decimal(payload.minimum_stock) + payload.average_daily_use * payload.lead_time_days
            shortage = max(Decimal(0), target - Decimal(payload.current_stock))
            db.add(ShortageCalculation(incident_id=payload.incident_id, warehouse_id=balance.warehouse_id, item_id=item.id,
                    available_quantity=Decimal(payload.current_stock), daily_consumption=payload.average_daily_use,
                    delivery_delay_days=payload.lead_time_days, reserve_quantity=Decimal(payload.minimum_stock),
                    target_quantity=target, shortage_quantity=shortage,
                    assumptions={"source":"explicit API input", "item_name":payload.item_name}, calculation_version="baseline-v1",
                    calculated_by=_user.id if _user else None))
            db.add(AuditEvent(actor_id=_user.id if _user else None, action="prediction.shortage", entity_type="inventory", entity_id=str(item.id),
                              warehouse_id=balance.warehouse_id, incident_id=payload.incident_id, after_data=result))
    return {"item_name": payload.item_name, **result}
