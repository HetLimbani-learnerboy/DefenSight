"""SQLAlchemy 2.0 schema. Counts use NUMERIC so arithmetic stays exact."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from geoalchemy2 import Geography
from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric,
    String, Text, UniqueConstraint, Uuid, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def uuid_pk():
    return mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4, server_default=text("gen_random_uuid()"))


def created_timestamp():
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class User(Base):
    __tablename__ = "users"
    id: Mapped[UUID] = uuid_pk()
    cognito_sub: Mapped[str | None] = mapped_column(String(255), unique=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = created_timestamp()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    role_links: Mapped[list["UserRole"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (CheckConstraint("role_name IN ('ADMINISTRATOR','INCIDENT_OFFICER','LOGISTICS_OFFICER','MAINTENANCE_OFFICER','REVIEWER')", name="ck_role_name"),)
    id: Mapped[UUID] = uuid_pk()
    role_name: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    user_links: Mapped[list["UserRole"]] = relationship(back_populates="role", cascade="all, delete-orphan")


class UserRole(Base):
    __tablename__ = "user_roles"
    user_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
    assigned_at: Mapped[datetime] = created_timestamp()
    user: Mapped[User] = relationship(back_populates="role_links")
    role: Mapped[Role] = relationship(back_populates="user_links")


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_incident_latitude"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_incident_longitude"),
        CheckConstraint("severity IN ('LOW','MEDIUM','HIGH','CRITICAL')", name="ck_incident_severity"),
        CheckConstraint("status IN ('REPORTED','UNDER_REVIEW','VERIFIED','RESOLVED','CLOSED')", name="ck_incident_status"),
        Index("ix_incidents_reported_at", "reported_at"), Index("ix_incidents_status_severity", "status", "severity"),
        Index("ix_incidents_location", "location", postgresql_using="gist"),
    )
    id: Mapped[UUID] = uuid_pk()
    incident_code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="MEDIUM")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="REPORTED")
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    location = mapped_column(Geography(geometry_type="POINT", srid=4326, spatial_index=False))
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    reported_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    current_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = created_timestamp()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    reporter: Mapped[User | None] = relationship()
    assessments: Mapped[list["IncidentAssessment"]] = relationship(back_populates="incident", cascade="all, delete-orphan", order_by="IncidentAssessment.revision")
    events: Mapped[list["IncidentEvent"]] = relationship(back_populates="incident", cascade="all, delete-orphan", order_by="IncidentEvent.event_time")


class IncidentAssessment(Base):
    __tablename__ = "incident_assessments"
    __table_args__ = (
        UniqueConstraint("incident_id", "revision", name="uq_incident_assessment_revision"),
        CheckConstraint("revision >= 0", name="ck_assessment_revision"),
        CheckConstraint("assessment_status IN ('unassessed','under_review','verified')", name="ck_assessment_status"),
        CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="ck_assessment_confidence"),
        Index("ix_assessments_incident_assessed_at", "incident_id", "assessed_at"),
    )
    id: Mapped[UUID] = uuid_pk()
    incident_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    assessment_status: Mapped[str] = mapped_column(String(30), nullable=False)
    findings: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    assessed_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    incident: Mapped[Incident] = relationship(back_populates="assessments")
    assessor: Mapped[User | None] = relationship()


class IncidentEvent(Base):
    __tablename__ = "incident_events"
    __table_args__ = (Index("ix_incident_events_timeline", "incident_id", "event_time"),)
    id: Mapped[UUID] = uuid_pk()
    incident_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    actor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    revision: Mapped[int | None] = mapped_column(Integer)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    incident: Mapped[Incident] = relationship(back_populates="events")


class Warehouse(Base):
    __tablename__ = "warehouses"
    __table_args__ = (
        CheckConstraint("latitude IS NULL OR latitude BETWEEN -90 AND 90", name="ck_warehouse_latitude"),
        CheckConstraint("longitude IS NULL OR longitude BETWEEN -180 AND 180", name="ck_warehouse_longitude"),
        CheckConstraint("(latitude IS NULL) = (longitude IS NULL)", name="ck_warehouse_coordinate_pair"),
        CheckConstraint("storage_capacity IS NULL OR storage_capacity >= 0", name="ck_warehouse_capacity"),
        Index("ix_warehouses_location", "location", postgresql_using="gist"),
    )
    id: Mapped[UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    address: Mapped[str | None] = mapped_column(Text)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    location = mapped_column(Geography(geometry_type="POINT", srid=4326, spatial_index=False))
    storage_capacity: Mapped[Decimal | None] = mapped_column(Numeric(14, 3))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = created_timestamp()
    equipment_items: Mapped[list["Equipment"]] = relationship(back_populates="warehouse")
    balances: Mapped[list["InventoryBalance"]] = relationship(back_populates="warehouse")


class Equipment(Base):
    __tablename__ = "equipment"
    __table_args__ = (
        CheckConstraint("condition IN ('EXCELLENT','GOOD','FAIR','POOR','IN_REPAIR','UNKNOWN')", name="ck_equipment_condition"),
        CheckConstraint("availability_status IN ('AVAILABLE','IN_USE','UNDER_MAINTENANCE','RETIRED')", name="ck_equipment_availability"),
        CheckConstraint("health_score IS NULL OR (health_score >= 0 AND health_score <= 100)", name="ck_equipment_health_score"),
        CheckConstraint("operating_hours >= 0", name="ck_equipment_operating_hours"),
        Index("ix_equipment_warehouse_status", "warehouse_id", "availability_status"),
    )
    id: Mapped[UUID] = uuid_pk()
    equipment_code: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    warehouse_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str | None] = mapped_column(String(120))
    serial_number: Mapped[str | None] = mapped_column(String(120), unique=True)
    condition: Mapped[str] = mapped_column(String(20), nullable=False, default="UNKNOWN")
    availability_status: Mapped[str] = mapped_column(String(30), nullable=False, default="AVAILABLE")
    health_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    operating_hours: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    last_inspected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_inspection_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_timestamp()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    warehouse: Mapped[Warehouse] = relationship(back_populates="equipment_items")
    maintenance_records: Mapped[list["MaintenanceRecord"]] = relationship(back_populates="equipment", cascade="all, delete-orphan")


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"
    __table_args__ = (Index("ix_maintenance_equipment_performed", "equipment_id", "performed_at"),)
    id: Mapped[UUID] = uuid_pk()
    equipment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False)
    maintenance_type: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str | None] = mapped_column(Text)
    performed_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    next_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    equipment: Mapped[Equipment] = relationship(back_populates="maintenance_records")


class InventoryItem(Base):
    __tablename__ = "inventory_items"
    id: Mapped[UUID] = uuid_pk()
    sku: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    unit: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_perishable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = created_timestamp()
    balances: Mapped[list["InventoryBalance"]] = relationship(back_populates="item")


class InventoryBalance(Base):
    __tablename__ = "inventory_balances"
    __table_args__ = (
        UniqueConstraint("warehouse_id", "item_id", name="uq_inventory_balance_warehouse_item"),
        CheckConstraint("quantity_on_hand >= 0", name="ck_balance_quantity_nonnegative"),
        CheckConstraint("reserved_quantity >= 0 AND reserved_quantity <= quantity_on_hand", name="ck_balance_reserved_range"),
        CheckConstraint("minimum_reserve >= 0", name="ck_balance_minimum_reserve"),
        Index("ix_inventory_balances_item", "item_id"),
    )
    id: Mapped[UUID] = uuid_pk()
    warehouse_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False)
    item_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    quantity_on_hand: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, default=0)
    reserved_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, default=0)
    minimum_reserve: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    warehouse: Mapped[Warehouse] = relationship(back_populates="balances")
    item: Mapped[InventoryItem] = relationship(back_populates="balances")
    batches: Mapped[list["InventoryBatch"]] = relationship(back_populates="balance", cascade="all, delete-orphan")


class InventoryBatch(Base):
    __tablename__ = "inventory_batches"
    __table_args__ = (
        CheckConstraint("quantity_on_hand >= 0", name="ck_batch_quantity_nonnegative"),
        UniqueConstraint("balance_id", "batch_number", name="uq_batch_number_per_balance"),
        Index("ix_inventory_batches_fefo", "balance_id", "expiry_date"),
    )
    id: Mapped[UUID] = uuid_pk()
    balance_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_balances.id", ondelete="CASCADE"), nullable=False)
    batch_number: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity_on_hand: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    expiry_date: Mapped[date | None] = mapped_column(Date)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    supplier_reference: Mapped[str | None] = mapped_column(String(160))
    balance: Mapped[InventoryBalance] = relationship(back_populates="batches")


class StockMovement(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("movement_type IN ('RECEIPT','ISSUE','ADJUSTMENT','TRANSFER_OUT','TRANSFER_IN','RESERVATION','RELEASE')", name="ck_stock_movement_type"),
        UniqueConstraint("idempotency_key", name="uq_stock_movement_idempotency"),
        Index("ix_stock_movement_balance_time", "balance_id", "occurred_at"),
    )
    id: Mapped[UUID] = uuid_pk()
    balance_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_balances.id", ondelete="RESTRICT"), nullable=False)
    movement_type: Mapped[str] = mapped_column(String(24), nullable=False)
    quantity_delta: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    reference_type: Mapped[str | None] = mapped_column(String(60))
    reference_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True))
    notes: Mapped[str | None] = mapped_column(Text)
    performed_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    idempotency_key: Mapped[str | None] = mapped_column(String(160))
    balance: Mapped[InventoryBalance] = relationship()


class ConsumptionRecord(Base):
    __tablename__ = "consumption_records"
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_consumption_quantity_positive"), Index("ix_consumption_history", "warehouse_id", "item_id", "consumed_at"))
    id: Mapped[UUID] = uuid_pk()
    warehouse_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False)
    item_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    consumed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    source: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)


class ShortageCalculation(Base):
    __tablename__ = "shortage_calculations"
    __table_args__ = (CheckConstraint("available_quantity >= 0 AND daily_consumption >= 0 AND delivery_delay_days >= 0 AND reserve_quantity >= 0 AND target_quantity >= 0 AND shortage_quantity >= 0", name="ck_shortage_values_nonnegative"), Index("ix_shortage_incident_time", "incident_id", "calculated_at"))
    id: Mapped[UUID] = uuid_pk()
    incident_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"))
    warehouse_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False)
    item_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    available_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    daily_consumption: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    delivery_delay_days: Mapped[int] = mapped_column(Integer, nullable=False)
    reserve_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    target_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    shortage_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    assumptions: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    calculation_version: Mapped[str] = mapped_column(String(40), nullable=False, default="baseline-v1")
    calculated_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    calculated_at: Mapped[datetime] = created_timestamp()


class DemandForecast(Base):
    __tablename__ = "demand_forecasts"
    __table_args__ = (CheckConstraint("forecast_end >= forecast_start", name="ck_forecast_dates"), CheckConstraint("lower_bound IS NULL OR lower_bound >= 0", name="ck_forecast_lower"), CheckConstraint("predicted_quantity >= 0", name="ck_forecast_predicted"), CheckConstraint("upper_bound IS NULL OR upper_bound >= predicted_quantity", name="ck_forecast_upper"), Index("ix_demand_forecasts_range", "warehouse_id", "item_id", "forecast_start", "forecast_end"))
    id: Mapped[UUID] = uuid_pk()
    warehouse_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False)
    item_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    forecast_start: Mapped[date] = mapped_column(Date, nullable=False)
    forecast_end: Mapped[date] = mapped_column(Date, nullable=False)
    predicted_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    lower_bound: Mapped[Decimal | None] = mapped_column(Numeric(14, 3))
    upper_bound: Mapped[Decimal | None] = mapped_column(Numeric(14, 3))
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), nullable=False)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    feature_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    generated_at: Mapped[datetime] = created_timestamp()


class MaintenancePrediction(Base):
    __tablename__ = "maintenance_predictions"
    __table_args__ = (CheckConstraint("risk_score >= 0 AND risk_score <= 1", name="ck_maintenance_prediction_risk"), Index("ix_maintenance_predictions_equipment_time", "equipment_id", "generated_at"))
    id: Mapped[UUID] = uuid_pk()
    equipment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("equipment.id", ondelete="RESTRICT"), nullable=False)
    risk_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)
    predicted_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), nullable=False)
    explanation: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    generated_at: Mapped[datetime] = created_timestamp()


class TransferRequestRecord(Base):
    __tablename__ = "transfer_requests"
    __table_args__ = (
        CheckConstraint("status IN ('DRAFT','PROPOSED','PENDING_APPROVAL','APPROVED','REJECTED','IN_TRANSIT','PARTIALLY_RECEIVED','COMPLETED','CANCELLED')", name="ck_transfer_status"),
        UniqueConstraint("idempotency_key", name="uq_transfer_request_idempotency"), Index("ix_transfer_status_created", "status", "created_at"),
    )
    id: Mapped[UUID] = uuid_pk()
    transfer_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    incident_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"))
    destination_warehouse_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="DRAFT")
    requested_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[str | None] = mapped_column(String(160))
    created_at: Mapped[datetime] = created_timestamp()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    lines: Mapped[list["TransferLine"]] = relationship(back_populates="request", cascade="all, delete-orphan")
    events: Mapped[list["TransferEvent"]] = relationship(back_populates="request", cascade="all, delete-orphan")


class TransferLine(Base):
    __tablename__ = "transfer_lines"
    __table_args__ = (CheckConstraint("requested_quantity >= 0 AND proposed_quantity >= 0 AND (approved_quantity IS NULL OR approved_quantity >= 0)", name="ck_transfer_line_quantities"), CheckConstraint("dispatched_quantity >= 0 AND (approved_quantity IS NULL OR dispatched_quantity <= approved_quantity)", name="ck_transfer_line_dispatch_range"), CheckConstraint("unit_cost_estimate IS NULL OR unit_cost_estimate >= 0", name="ck_transfer_line_cost"), Index("ix_transfer_lines_request", "request_id"))
    id: Mapped[UUID] = uuid_pk()
    request_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("transfer_requests.id", ondelete="CASCADE"), nullable=False)
    source_warehouse_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False)
    item_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    requested_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    proposed_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    approved_quantity: Mapped[Decimal | None] = mapped_column(Numeric(14, 3))
    dispatched_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, default=0, server_default="0")
    dispatched_batches: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb"))
    unit_cost_estimate: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    transport_capacity_applied: Mapped[Decimal | None] = mapped_column(Numeric(14, 3))
    explanation: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    request: Mapped[TransferRequestRecord] = relationship(back_populates="lines")
    receipts: Mapped[list["TransferReceipt"]] = relationship(back_populates="line", cascade="all, delete-orphan")


class TransferEvent(Base):
    __tablename__ = "transfer_events"
    __table_args__ = (Index("ix_transfer_events_timeline", "request_id", "occurred_at"),)
    id: Mapped[UUID] = uuid_pk()
    request_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("transfer_requests.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    actor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    notes: Mapped[str | None] = mapped_column(Text)
    event_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    request: Mapped[TransferRequestRecord] = relationship(back_populates="events")


class TransferReceipt(Base):
    __tablename__ = "transfer_receipts"
    __table_args__ = (CheckConstraint("received_quantity > 0", name="ck_receipt_quantity_positive"), CheckConstraint("damaged_quantity >= 0 AND damaged_quantity <= received_quantity", name="ck_receipt_damaged_range"), Index("ix_transfer_receipts_line", "transfer_line_id", "received_at"))
    id: Mapped[UUID] = uuid_pk()
    transfer_line_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("transfer_lines.id", ondelete="RESTRICT"), nullable=False)
    received_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    damaged_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, default=0, server_default="0")
    received_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    condition_notes: Mapped[str | None] = mapped_column(Text)
    batch_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_batches.id", ondelete="SET NULL"))
    receipt_reference: Mapped[str | None] = mapped_column(String(120))
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    line: Mapped[TransferLine] = relationship(back_populates="receipts")


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_occurred_at", "occurred_at"), Index("ix_audit_entity", "entity_type", "entity_id"), Index("ix_audit_incident", "incident_id", "occurred_at"))
    id: Mapped[UUID] = uuid_pk()
    actor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(160), nullable=False)
    incident_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="RESTRICT"))
    warehouse_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"))
    before_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    after_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    request_id: Mapped[str | None] = mapped_column(String(100))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Attachment(Base):
    __tablename__ = "attachments"
    __table_args__ = (CheckConstraint("file_size_bytes >= 0", name="ck_attachment_size"), Index("ix_attachments_incident", "incident_id", "created_at"))
    id: Mapped[UUID] = uuid_pk()
    incident_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    uploaded_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    s3_bucket: Mapped[str] = mapped_column(String(180), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(160), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = created_timestamp()


class ReportRecord(Base):
    __tablename__ = "report_records"
    id: Mapped[UUID] = uuid_pk()
    report_type: Mapped[str] = mapped_column(String(80), nullable=False)
    generated_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    s3_bucket: Mapped[str | None] = mapped_column(String(180))
    s3_key: Mapped[str | None] = mapped_column(String(1024))
    filters: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    generated_at: Mapped[datetime] = created_timestamp()

