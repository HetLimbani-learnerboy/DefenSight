from uuid import UUID
from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import require_roles
from app.models.schemas import EquipmentCreate, MaintenanceRecordCreate
from app.repositories.store import list_records, create_record, add_audit
from app.db.dependencies import get_db
from app.db.models import AuditEvent, Equipment, MaintenanceRecord

router = APIRouter(prefix="/equipment", tags=["Equipment"])

@router.get("")
def list_equipment(warehouse_id: str | None = None, condition: str | None = None,
                   limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    return list_records("equipment", limit, offset, {"warehouse_id": warehouse_id, "condition": condition})

@router.post("", status_code=201)
def create_equipment(payload: EquipmentCreate, _user=Depends(require_roles("ADMINISTRATOR", "MAINTENANCE_OFFICER"))):
    item = create_record("equipment", payload.model_dump(), audit_action="equipment.created", actor_id=_user.id if _user else None)
    return item


@router.get("/{equipment_id}")
def get_equipment(equipment_id: UUID, _user=Depends(require_roles("ADMINISTRATOR", "MAINTENANCE_OFFICER", "LOGISTICS_OFFICER", "INCIDENT_OFFICER", "REVIEWER")),
                  db: Session = Depends(get_db)):
    row = db.get(Equipment, equipment_id)
    if row is None:
        raise HTTPException(404, "Equipment not found.")
    from app.repositories.store import _equipment_json
    return _equipment_json(row)


def _maintenance_json(record: MaintenanceRecord):
    return {"id": str(record.id), "equipment_id": str(record.equipment_id),
            "maintenance_type": record.maintenance_type, "description": record.description,
            "outcome": record.outcome, "performed_by": str(record.performed_by) if record.performed_by else None,
            "performed_at": record.performed_at.isoformat() if record.performed_at else None,
            "next_due_at": record.next_due_at.isoformat() if record.next_due_at else None,
            "cost": str(record.cost) if record.cost is not None else None}


@router.get("/{equipment_id}/maintenance")
def list_maintenance(equipment_id: UUID, limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                     _user=Depends(require_roles("ADMINISTRATOR", "MAINTENANCE_OFFICER", "LOGISTICS_OFFICER", "INCIDENT_OFFICER", "REVIEWER")),
                     db: Session = Depends(get_db)):
    if db.get(Equipment, equipment_id) is None:
        raise HTTPException(404, "Equipment not found.")
    rows = db.scalars(select(MaintenanceRecord).where(MaintenanceRecord.equipment_id == equipment_id)
                      .order_by(MaintenanceRecord.performed_at.desc()).offset(offset).limit(limit)).all()
    return [_maintenance_json(row) for row in rows]


@router.post("/{equipment_id}/maintenance", status_code=201)
def create_maintenance(equipment_id: UUID, payload: MaintenanceRecordCreate,
                       user=Depends(require_roles("ADMINISTRATOR", "MAINTENANCE_OFFICER")),
                       db: Session = Depends(get_db)):
    equipment = db.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(404, "Equipment not found.")
    if payload.performed_at and payload.next_due_at and payload.next_due_at < payload.performed_at:
        raise HTTPException(422, "next_due_at cannot be earlier than performed_at.")
    record = MaintenanceRecord(equipment_id=equipment_id, performed_by=user.id,
                               **payload.model_dump(exclude_none=True))
    db.add(record)
    db.flush()
    db.add(AuditEvent(actor_id=user.id, action="equipment.maintenance_recorded", entity_type="equipment",
                      entity_id=str(equipment_id), after_data={"maintenance_record_id": str(record.id),
                      "maintenance_type": record.maintenance_type}))
    db.flush()
    return _maintenance_json(record)
