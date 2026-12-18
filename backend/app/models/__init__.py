"""ORM exports for migrations; request/response schemas remain in schemas.py."""
from app.db.models import (
    Attachment, AuditEvent, ConsumptionRecord, DemandForecast, Equipment,
    Incident, IncidentAssessment, IncidentEvent, InventoryBalance,
    InventoryBatch, InventoryItem, MaintenancePrediction, MaintenanceRecord,
    ReportRecord, Role, ShortageCalculation, StockMovement, TransferEvent,
    TransferLine, TransferReceipt, TransferRequestRecord, User, UserRole, Warehouse,
)

__all__ = [name for name in globals() if not name.startswith("_")]
