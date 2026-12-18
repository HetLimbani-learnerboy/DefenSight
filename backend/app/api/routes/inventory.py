from datetime import datetime
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.security import require_roles
from app.models.schemas import InventoryCreate, ConsumptionCreate
from app.repositories.store import list_records, create_record, add_audit
from app.db.dependencies import get_db
from app.db.models import (AuditEvent, ConsumptionRecord, InventoryBalance, InventoryBatch,
                           InventoryItem, StockMovement, Warehouse)

router = APIRouter(prefix="/inventory", tags=["Inventory"])

@router.get("")
def list_inventory(warehouse_id: str | None = None, item_name: str | None = None,
                   limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    return list_records("inventory", limit, offset, {"warehouse_id": warehouse_id, "item_name": item_name})

@router.post("", status_code=201)
def create_inventory(payload: InventoryCreate, _user=Depends(require_roles("ADMINISTRATOR", "LOGISTICS_OFFICER"))):
    item = create_record("inventory", payload.model_dump(), audit_action="inventory.created", actor_id=_user.id if _user else None)
    return item


def _consumption_json(row: ConsumptionRecord):
    return {"id": str(row.id), "warehouse_id": str(row.warehouse_id), "item_id": str(row.item_id),
            "quantity": str(row.quantity), "consumed_at": row.consumed_at.isoformat() if row.consumed_at else None,
            "source": row.source, "notes": row.notes}


@router.post("/consume", status_code=201)
def consume_inventory(payload: ConsumptionCreate,
                      user=Depends(require_roles("ADMINISTRATOR", "LOGISTICS_OFFICER")),
                      db: Session = Depends(get_db)):
    db.execute(select(func.pg_advisory_xact_lock(func.hashtext(payload.idempotency_key))))
    prior = db.scalar(select(StockMovement).where(StockMovement.idempotency_key == payload.idempotency_key))
    if prior is not None:
        if prior.reference_type != "consumption" or prior.reference_id is None:
            raise HTTPException(409, "Idempotency key was already used for another stock operation.")
        prior_record = db.get(ConsumptionRecord, prior.reference_id)
        if prior_record is None:
            raise HTTPException(409, "The previous idempotent operation has no consumption record.")
        if prior_record.warehouse_id != payload.warehouse_id or prior_record.item_id != payload.item_id:
            raise HTTPException(409, "Idempotency key was already used for a different warehouse or item.")
        return _consumption_json(prior_record)

    balance = db.scalar(select(InventoryBalance).where(
        InventoryBalance.warehouse_id == payload.warehouse_id,
        InventoryBalance.item_id == payload.item_id,
    ).with_for_update())
    if balance is None:
        raise HTTPException(404, "Inventory balance not found.")
    item = db.get(InventoryItem, payload.item_id)
    if db.get(Warehouse, payload.warehouse_id) is None or item is None:
        raise HTTPException(404, "Warehouse or inventory item not found.")
    minimum_available = Decimal(balance.quantity_on_hand) - Decimal(balance.reserved_quantity) - Decimal(balance.minimum_reserve)
    if payload.quantity > max(Decimal(0), minimum_available):
        raise HTTPException(422, "Consumption would use reserved stock or reduce stock below the minimum reserve.")

    batch_rows = db.scalars(select(InventoryBatch).where(
        InventoryBatch.balance_id == balance.id,
        InventoryBatch.quantity_on_hand > 0,
        (InventoryBatch.expiry_date.is_(None)) | (InventoryBatch.expiry_date >= datetime.now(ZoneInfo("Asia/Kolkata")).date()),
    ).order_by(InventoryBatch.expiry_date.asc().nulls_last(), InventoryBatch.received_at.asc())
      .with_for_update()).all()
    if batch_rows:
        remaining = payload.quantity
        for batch in batch_rows:
            take = min(remaining, Decimal(batch.quantity_on_hand))
            if take > 0:
                batch.quantity_on_hand -= take
                remaining -= take
            if remaining == 0:
                break
        if remaining > 0:
            raise HTTPException(422, "Eligible unexpired batches do not cover this consumption.")
    elif item.is_perishable:
        raise HTTPException(422, "Perishable stock has no eligible, unexpired batches.")

    balance.quantity_on_hand -= payload.quantity
    record = ConsumptionRecord(warehouse_id=payload.warehouse_id, item_id=payload.item_id, quantity=payload.quantity,
                               source=payload.source, notes=payload.notes)
    db.add(record)
    db.flush()
    db.add(StockMovement(balance_id=balance.id, movement_type="ISSUE", quantity_delta=-payload.quantity,
                         reference_type="consumption", reference_id=record.id, performed_by=user.id,
                         idempotency_key=payload.idempotency_key, notes=payload.notes))
    db.add(AuditEvent(actor_id=user.id, action="inventory.consumed", entity_type="inventory_balance",
                      entity_id=str(balance.id), warehouse_id=payload.warehouse_id,
                         after_data={"consumption_id": str(record.id), "quantity": str(payload.quantity),
                                  "idempotency_key": payload.idempotency_key}))
    db.flush()
    return _consumption_json(record)


@router.get("/consumption")
def list_consumption(warehouse_id: UUID | None = None, item_id: UUID | None = None,
                     limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                     _user=Depends(require_roles("ADMINISTRATOR", "LOGISTICS_OFFICER", "INCIDENT_OFFICER", "REVIEWER")),
                     db: Session = Depends(get_db)):
    query = select(ConsumptionRecord).order_by(ConsumptionRecord.consumed_at.desc())
    if warehouse_id:
        query = query.where(ConsumptionRecord.warehouse_id == warehouse_id)
    if item_id:
        query = query.where(ConsumptionRecord.item_id == item_id)
    return [_consumption_json(row) for row in db.scalars(query.offset(offset).limit(limit)).all()]


@router.get("/movements")
def list_stock_movements(warehouse_id: UUID | None = None, item_id: UUID | None = None,
                         limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                         _user=Depends(require_roles("ADMINISTRATOR", "LOGISTICS_OFFICER", "INCIDENT_OFFICER", "REVIEWER")),
                         db: Session = Depends(get_db)):
    query = select(StockMovement).join(InventoryBalance).order_by(StockMovement.occurred_at.desc())
    if warehouse_id:
        query = query.where(InventoryBalance.warehouse_id == warehouse_id)
    if item_id:
        query = query.where(InventoryBalance.item_id == item_id)
    rows = db.scalars(query.offset(offset).limit(limit)).all()
    return [{"id": str(row.id), "balance_id": str(row.balance_id), "movement_type": row.movement_type,
             "quantity_delta": str(row.quantity_delta), "reference_type": row.reference_type,
             "reference_id": str(row.reference_id) if row.reference_id else None,
             "notes": row.notes, "occurred_at": row.occurred_at.isoformat(),
             "idempotency_key": row.idempotency_key} for row in rows]
