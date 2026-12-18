from datetime import datetime, timezone
from typing import Literal, Optional
from pydantic import BaseModel, Field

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

class TransferRequest(BaseModel):
    item_name: str
    source_warehouse: str
    destination_warehouse: str
    source_quantity: int = Field(ge=0)
    destination_quantity: int = Field(ge=0)
    destination_required: int = Field(gt=0)
    minimum_reserve: int = Field(default=0, ge=0)
    transport_capacity: int = Field(default=100, gt=0)
