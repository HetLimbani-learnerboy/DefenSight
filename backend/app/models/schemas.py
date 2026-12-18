from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID
from math import isfinite
from pydantic import BaseModel, ConfigDict, Field, ValidationError, ValidationInfo, field_validator, model_validator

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

class MaintenanceRecordCreate(BaseModel):
    maintenance_type: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=4000)
    outcome: Optional[str] = Field(default=None, max_length=4000)
    performed_at: datetime | None = None
    next_due_at: datetime | None = None
    cost: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)

    @field_validator("performed_at", "next_due_at")
    @classmethod
    def normalize_timestamp(cls, value):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value

class InventoryCreate(BaseModel):
    warehouse_id: str = Field(min_length=1, max_length=40)
    item_name: str = Field(min_length=1, max_length=160)
    quantity: int = Field(ge=0)
    minimum_stock: int = Field(default=10, ge=0)
    expiry_date: Optional[str] = None

    @field_validator("expiry_date")
    @classmethod
    def valid_expiry_date(cls, value):
        if value is not None:
            try:
                date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("expiry_date must use YYYY-MM-DD format") from exc
        return value

class ConsumptionCreate(BaseModel):
    warehouse_id: UUID
    item_id: UUID
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    idempotency_key: str = Field(min_length=8, max_length=160)
    source: str = Field(default="manual", min_length=1, max_length=80)
    notes: Optional[str] = Field(default=None, max_length=1000)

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

class WarehouseCreate(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    address: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    storage_capacity: Optional[Decimal] = Field(default=None, ge=0, max_digits=14, decimal_places=3)

    @model_validator(mode="after")
    def coordinate_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be supplied together")
        return self

class TransferLineCreate(BaseModel):
    source_warehouse_id: UUID
    item_id: UUID
    requested_quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    transport_capacity: Optional[Decimal] = Field(default=None, gt=0, max_digits=14, decimal_places=3)
    unit_cost_estimate: Optional[Decimal] = Field(default=None, ge=0, max_digits=14, decimal_places=2)

class TransferCreate(BaseModel):
    destination_warehouse_id: UUID
    incident_id: Optional[UUID] = None
    idempotency_key: str = Field(min_length=8, max_length=160)
    lines: list[TransferLineCreate] = Field(min_length=1)

class TransferDecision(BaseModel):
    note: Optional[str] = Field(default=None, max_length=1000)

class TransferReject(TransferDecision):
    reason: str = Field(min_length=1, max_length=1000, pattern=r"\S")

class TransferReceiptInput(BaseModel):
    transfer_line_id: UUID
    received_quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    damaged_quantity: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=3)
    idempotency_key: str = Field(min_length=8, max_length=150)
    condition_notes: Optional[str] = None
    receipt_reference: Optional[str] = None

    @model_validator(mode="after")
    def damaged_does_not_exceed_received(self):
        if self.damaged_quantity > self.received_quantity:
            raise ValueError("damaged_quantity cannot exceed received_quantity")
        return self

class ReportExportCreate(BaseModel):
    report_type: Literal["incidents", "equipment", "inventory", "transfers", "audit"]
    filters: dict[str, str] = Field(default_factory=dict)
    limit: int = Field(default=1000, ge=1, le=5000)
