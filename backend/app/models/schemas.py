from datetime import datetime, timezone
from math import isfinite
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, ValidationError, ValidationInfo, field_validator

def utc_now():
    return datetime.now(timezone.utc).isoformat()

class IncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    category: str = "Infrastructure"
    description: str = ""
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    assessment_status: Literal["unassessed", "under_review", "verified"] = "unassessed"

class AssessmentCreate(BaseModel):
    assessment_status: Literal["under_review", "verified"]
    note: str = Field(min_length=1, max_length=1000, pattern=r"\S")
    revision: int = Field(ge=0)

class EquipmentCreate(BaseModel):
    name: str
    category: str
    warehouse_id: str
    condition: Literal["healthy", "monitor", "maintenance", "critical"] = "healthy"
    health_score: float = Field(default=100, ge=0, le=100)
    serial_number: Optional[str] = None

class InventoryCreate(BaseModel):
    warehouse_id: str
    item_name: str
    quantity: int = Field(ge=0)
    minimum_stock: int = Field(default=10, ge=0)
    expiry_date: Optional[str] = None

class DecisionInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    item_name: str = Field(min_length=1)

    @field_validator("*", mode="before")
    @classmethod
    def validate_input(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("Boolean values are not accepted.")
        # FastAPI echoes rejected inputs. NaN and infinity, even inside an invalid
        # collection, would otherwise make the 422 response itself invalid JSON.
        if isinstance(value, float) and not isfinite(value):
            raise ValidationError.from_exception_data(
                cls.__name__, [{"type": "finite_number", "input": str(value)}]
            )
        if isinstance(value, (list, dict)):
            raise ValidationError.from_exception_data(cls.__name__, [{
                "type": "value_error", "input": str(value), "ctx": {"error": "Expected a single value."}
            }])
        return value


class TransferRequest(DecisionInput):
    source_warehouse: str = Field(min_length=1)
    destination_warehouse: str = Field(min_length=1)
    source_quantity: int = Field(ge=0)
    destination_quantity: int = Field(ge=0)
    destination_required: int = Field(gt=0)
    minimum_reserve: int = Field(default=0, ge=0)
    transport_capacity: int = Field(default=100, gt=0)

    @field_validator("destination_warehouse")
    @classmethod
    def distinct_warehouses(cls, destination: str, info: ValidationInfo) -> str:
        if destination == info.data.get("source_warehouse"):
            raise ValueError("Source and destination warehouses must be different.")
        return destination
