from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.db.dependencies import get_db
from app.db.models import AuditEvent, Warehouse
from app.models.schemas import WarehouseCreate

router = APIRouter(prefix="/warehouses", tags=["Warehouses"])


def _warehouse_json(row):
    return {"id": str(row.id), "code": row.code, "name": row.name, "address": row.address,
            "latitude": float(row.latitude) if row.latitude is not None else None,
            "longitude": float(row.longitude) if row.longitude is not None else None,
            "storage_capacity": str(row.storage_capacity) if row.storage_capacity is not None else None,
            "is_active": row.is_active, "created_at": row.created_at.isoformat()}


@router.get("")
def list_warehouses(active: bool | None = Query(default=None), limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                    _user=Depends(get_current_user), db: Session = Depends(get_db)):
    query = select(Warehouse).order_by(Warehouse.code).offset(offset).limit(limit)
    if active is not None:
        query = query.where(Warehouse.is_active == active)
    return [_warehouse_json(row) for row in db.scalars(query).all()]


@router.post("", status_code=201)
def create_warehouse(payload: WarehouseCreate, user=Depends(require_roles("ADMINISTRATOR", "LOGISTICS_OFFICER")), db: Session = Depends(get_db)):
    if db.scalar(select(Warehouse.id).where(Warehouse.code == payload.code)):
        raise HTTPException(409, "Warehouse code already exists.")
    values = payload.model_dump()
    row = Warehouse(**values)
    db.add(row); db.flush()
    if payload.latitude is not None and payload.longitude is not None:
        row.location = f"SRID=4326;POINT({payload.longitude} {payload.latitude})"
    db.add(AuditEvent(actor_id=user.id, action="warehouse.created", entity_type="warehouse", entity_id=str(row.id),
                      after_data={"code": row.code, "name": row.name}))
    db.flush()
    return _warehouse_json(row)
