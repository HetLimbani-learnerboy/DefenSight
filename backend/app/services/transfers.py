from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from app.db.models import (AuditEvent, InventoryBalance, InventoryBatch, InventoryItem, StockMovement,
                           TransferEvent, TransferLine, TransferReceipt, TransferRequestRecord, Warehouse)
from app.models.schemas import TransferCreate, TransferReceiptInput
from app.services.inventory import fefo_plan, usable_quantity


def _require_transfer(session: Session, transfer_id: UUID, *, lock=False) -> TransferRequestRecord:
    query = select(TransferRequestRecord).options(selectinload(TransferRequestRecord.lines), selectinload(TransferRequestRecord.events)).where(TransferRequestRecord.id == transfer_id)
    if lock:
        query = query.with_for_update()
    request = session.scalar(query)
    if not request:
        raise HTTPException(404, "Transfer request not found")
    return request


def create_transfer(session: Session, payload: TransferCreate, actor_id: UUID | None = None):
    session.execute(select(func.pg_advisory_xact_lock(func.hashtext(payload.idempotency_key))))
    existing = session.scalar(select(TransferRequestRecord).where(TransferRequestRecord.idempotency_key == payload.idempotency_key))
    if existing:
        return transfer_json(_require_transfer(session, existing.id))
    destination = session.get(Warehouse, payload.destination_warehouse_id)
    if not destination or not destination.is_active:
        raise HTTPException(422, "Destination warehouse is missing or inactive.")
    record = TransferRequestRecord(transfer_code="TR-" + uuid4().hex[:12].upper(), destination_warehouse_id=destination.id,
                                   incident_id=payload.incident_id, status="PROPOSED", requested_by=actor_id,
                                   idempotency_key=payload.idempotency_key)
    session.add(record)
    session.flush()
    planned_by_balance: dict[UUID, Decimal] = {}
    for requested in payload.lines:
        if requested.source_warehouse_id == destination.id:
            raise HTTPException(422, "Source and destination warehouses must be different.")
        source = session.get(Warehouse, requested.source_warehouse_id)
        item = session.get(InventoryItem, requested.item_id)
        if not source or not source.is_active or not item or not item.is_active:
            raise HTTPException(422, "Source warehouse or inventory item is missing or inactive.")
        balance = session.scalar(select(InventoryBalance).where(InventoryBalance.warehouse_id == source.id,
                                   InventoryBalance.item_id == item.id).with_for_update())
        if not balance:
            raise HTTPException(422, f"No {item.name} balance at {source.code}.")
        quantity_available = _transferable(session, balance, item.is_perishable)
        quantity_available = max(Decimal(0), quantity_available - planned_by_balance.get(balance.id, Decimal(0)))
        capacity = requested.transport_capacity if requested.transport_capacity is not None else requested.requested_quantity
        quantity = min(requested.requested_quantity, quantity_available, capacity)
        if quantity <= 0:
            raise HTTPException(422, f"No feasible transfer from {source.code} after reservations and reserve.")
        planned_by_balance[balance.id] = planned_by_balance.get(balance.id, Decimal(0)) + quantity
        record.lines.append(TransferLine(source_warehouse_id=source.id, item_id=item.id,
                                 requested_quantity=requested.requested_quantity, proposed_quantity=quantity,
                                 unit_cost_estimate=requested.unit_cost_estimate, transport_capacity_applied=capacity,
                                 explanation={"available_after_reserve": str(quantity_available), "item": item.name}))
    record.events.append(TransferEvent(event_type="PROPOSED", actor_id=actor_id,
                                       event_data={"line_count": len(payload.lines)}))
    session.add(AuditEvent(actor_id=actor_id, action="transfer.proposed", entity_type="transfer", entity_id=str(record.id),
                           incident_id=record.incident_id, warehouse_id=record.destination_warehouse_id,
                           after_data={"transfer_code": record.transfer_code, "line_count": len(payload.lines)}))
    session.flush()
    return transfer_json(_require_transfer(session, record.id))


def _transferable(session: Session, balance: InventoryBalance, perishable: bool) -> Decimal:
    eligible = None
    if perishable:
        today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
        batch_total = session.scalar(select(func.coalesce(func.sum(InventoryBatch.quantity_on_hand), 0)).where(
            InventoryBatch.balance_id == balance.id,
            (InventoryBatch.expiry_date.is_(None)) | (InventoryBatch.expiry_date >= today)))
        eligible = [(today, Decimal(batch_total or 0))]
    return usable_quantity(Decimal(balance.quantity_on_hand), Decimal(balance.reserved_quantity),
                           Decimal(balance.minimum_reserve), eligible)


def submit_transfer(session: Session, transfer_id: UUID, actor_id: UUID | None = None, note: str | None = None):
    record = _require_transfer(session, transfer_id, lock=True)
    if record.status not in {"DRAFT", "PROPOSED"}:
        raise HTTPException(409, "Only a draft or proposed transfer can be submitted.")
    record.status = "PENDING_APPROVAL"
    _event_audit(session, record, "SUBMITTED", "transfer.submitted", actor_id, note)
    return transfer_json(record)


def decide_transfer(session: Session, transfer_id: UUID, approve: bool, actor_id: UUID | None = None, reason: str | None = None):
    record = _require_transfer(session, transfer_id, lock=True)
    if record.status != "PENDING_APPROVAL":
        raise HTTPException(409, "Transfer must be pending approval.")
    if approve:
        record.status = "APPROVED"
        record.approved_by = actor_id
        record.approved_at = func.now()
        for line in record.lines:
            line.approved_quantity = line.proposed_quantity
        event, action = "APPROVED", "transfer.approved"
    else:
        if not reason or not reason.strip():
            raise HTTPException(422, "A rejection reason is required.")
        record.status = "REJECTED"
        record.rejection_reason = reason.strip()
        event, action = "REJECTED", "transfer.rejected"
    _event_audit(session, record, event, action, actor_id, reason)
    return transfer_json(record)


def dispatch_transfer(session: Session, transfer_id: UUID, actor_id: UUID | None = None, note: str | None = None):
    record = _require_transfer(session, transfer_id, lock=True)
    if record.status != "APPROVED":
        raise HTTPException(409, "Only an approved transfer can be dispatched.")
    warehouse_ids = sorted({line.source_warehouse_id for line in record.lines}, key=str)
    session.scalars(select(Warehouse).where(Warehouse.id.in_(warehouse_ids)).order_by(Warehouse.id).with_for_update()).all()
    item_ids = {line.item_id for line in record.lines}
    balances = session.scalars(select(InventoryBalance).where(
        InventoryBalance.warehouse_id.in_(warehouse_ids), InventoryBalance.item_id.in_(item_ids)
    ).order_by(InventoryBalance.id).with_for_update()).all()
    by_source_item = {(balance.warehouse_id, balance.item_id): balance for balance in balances}

    for line in record.lines:
        quantity = Decimal(line.approved_quantity or 0)
        source = by_source_item.get((line.source_warehouse_id, line.item_id))
        item = session.get(InventoryItem, line.item_id)
        if quantity <= 0 or source is None:
            raise HTTPException(409, "Approved transfer line has no dispatchable quantity or source balance.")
        if _transferable(session, source, bool(item and item.is_perishable)) < quantity:
            raise HTTPException(409, "Source stock, reserve or eligible batches changed; transfer cannot be dispatched.")
        batches = _dispatch_fefo_batches(session, source, quantity) if item and item.is_perishable else []
        source.quantity_on_hand -= quantity
        line.dispatched_quantity = quantity
        line.dispatched_batches = batches
        session.add(StockMovement(
            balance_id=source.id,
            movement_type="TRANSFER_OUT",
            quantity_delta=-quantity,
            reference_type="transfer_dispatch",
            reference_id=record.id,
            performed_by=actor_id,
            idempotency_key=f"transfer-dispatch:{line.id}",
            notes="Stock dispatched and moved into transit.",
        ))
    record.status = "IN_TRANSIT"
    session.flush()
    _event_audit(session, record, "DISPATCHED", "transfer.dispatched", actor_id, note,
                 {"line_count": len(record.lines), "stock_decremented": True})
    return transfer_json(record)


def receive_transfer(session: Session, transfer_id: UUID, payload: TransferReceiptInput, actor_id: UUID | None = None):
    record = _require_transfer(session, transfer_id, lock=True)
    line = next((entry for entry in record.lines if entry.id == payload.transfer_line_id), None)
    if not line:
        raise HTTPException(404, "Transfer line not found.")
    duplicate = session.scalar(select(TransferReceipt).where(TransferReceipt.idempotency_key == payload.idempotency_key))
    if duplicate:
        if duplicate.transfer_line_id != line.id:
            raise HTTPException(409, "Receipt idempotency key was already used for another line.")
        return transfer_json(record)
    if record.status not in {"IN_TRANSIT", "PARTIALLY_RECEIVED"}:
        raise HTTPException(409, "Transfer must be in transit before receipt.")
    dispatched = Decimal(line.dispatched_quantity or 0)
    already_received = session.scalar(select(func.coalesce(func.sum(TransferReceipt.received_quantity), 0)).where(TransferReceipt.transfer_line_id == line.id))
    if dispatched <= 0 or payload.received_quantity + Decimal(already_received or 0) > dispatched:
        raise HTTPException(422, "Received quantity exceeds the dispatched quantity still in transit.")
    session.scalar(select(Warehouse.id).where(Warehouse.id == record.destination_warehouse_id).with_for_update())
    destination = session.scalar(select(InventoryBalance).where(
        InventoryBalance.warehouse_id == record.destination_warehouse_id,
        InventoryBalance.item_id == line.item_id,
    ).with_for_update())
    item = session.get(InventoryItem, line.item_id)
    if destination is None:
        destination = InventoryBalance(warehouse_id=record.destination_warehouse_id, item_id=line.item_id,
                                       quantity_on_hand=0, reserved_quantity=0, minimum_reserve=0)
        session.add(destination)
        session.flush()
    usable_received = payload.received_quantity - payload.damaged_quantity
    destination.quantity_on_hand += usable_received
    if item and item.is_perishable:
        batch_id = _receive_dispatched_batches(session, line, destination, usable_received)
    else:
        batch_id = None
    receipt = TransferReceipt(transfer_line_id=line.id, received_quantity=payload.received_quantity,
                              damaged_quantity=payload.damaged_quantity, received_by=actor_id,
                              condition_notes=payload.condition_notes, receipt_reference=payload.receipt_reference,
                              batch_id=batch_id, idempotency_key=payload.idempotency_key)
    line.receipts.append(receipt)
    if usable_received > 0:
        session.add(StockMovement(balance_id=destination.id, movement_type="TRANSFER_IN", quantity_delta=usable_received,
                                  reference_type="transfer_receipt", reference_id=record.id, performed_by=actor_id,
                                  idempotency_key=payload.idempotency_key + ":in"))
    session.flush()
    received_all = all((session.scalar(select(func.coalesce(func.sum(TransferReceipt.received_quantity), 0)).where(TransferReceipt.transfer_line_id == ln.id)) or 0) >= (ln.dispatched_quantity or 0) for ln in record.lines)
    record.status = "COMPLETED" if received_all else "PARTIALLY_RECEIVED"
    _event_audit(session, record, "RECEIVED", "transfer.received", actor_id, payload.condition_notes,
                 {"line_id": str(line.id), "quantity": str(payload.received_quantity),
                  "damaged_quantity": str(payload.damaged_quantity), "stocked_quantity": str(usable_received),
                  "idempotency_key": payload.idempotency_key})
    return transfer_json(record)


def _dispatch_fefo_batches(session: Session, source: InventoryBalance, quantity: Decimal) -> list[dict]:
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    batches = session.scalars(select(InventoryBatch).where(InventoryBatch.balance_id == source.id,
                              InventoryBatch.quantity_on_hand > 0,
                              (InventoryBatch.expiry_date.is_(None)) | (InventoryBatch.expiry_date >= today))
                              .order_by(InventoryBatch.expiry_date.asc().nulls_last(), InventoryBatch.received_at.asc()).with_for_update()).all()
    plan = fefo_plan([{"id": batch.id, "batch": batch, "expiry_date": batch.expiry_date,
                       "quantity": batch.quantity_on_hand, "received_at": batch.received_at} for batch in batches], quantity, today)
    dispatched = []
    for descriptor, amount in plan:
        batch = descriptor["batch"]
        batch.quantity_on_hand -= amount
        dispatched.append({
            "batch_number": batch.batch_number,
            "quantity": str(amount),
            "received_quantity": "0",
            "expiry_date": batch.expiry_date.isoformat() if batch.expiry_date else None,
            "supplier_reference": batch.supplier_reference,
        })
    if sum((Decimal(batch["quantity"]) for batch in dispatched), Decimal(0)) != quantity:
        raise HTTPException(409, "Eligible batches no longer cover the approved transfer quantity.")
    return dispatched


def _receive_dispatched_batches(session: Session, line: TransferLine, destination: InventoryBalance,
                                quantity: Decimal):
    remaining = quantity
    snapshots = [dict(batch) for batch in (line.dispatched_batches or [])]
    touched_ids = []
    for index, batch in enumerate(snapshots):
        sent = Decimal(batch["quantity"])
        received = Decimal(batch.get("received_quantity", "0"))
        available = sent - received
        amount = min(remaining, available)
        if amount <= 0:
            continue
        batch_number = f"TR-{line.id.hex[:12]}-{index + 1:03d}"
        destination_batch = session.scalar(select(InventoryBatch).where(
            InventoryBatch.balance_id == destination.id,
            InventoryBatch.batch_number == batch_number,
        ).with_for_update())
        if destination_batch is None:
            from datetime import date
            destination_batch = InventoryBatch(
                balance_id=destination.id,
                batch_number=batch_number,
                quantity_on_hand=amount,
                expiry_date=date.fromisoformat(batch["expiry_date"]) if batch.get("expiry_date") else None,
                supplier_reference=f"Transfer line {line.id}; source batch {batch['batch_number']}",
            )
            session.add(destination_batch)
            session.flush()
        else:
            destination_batch.quantity_on_hand += amount
        batch["received_quantity"] = str(received + amount)
        touched_ids.append(destination_batch.id)
        remaining -= amount
        if remaining == 0:
            break
    if remaining != 0:
        raise HTTPException(409, "Dispatched batch ledger does not cover the receipt quantity.")
    line.dispatched_batches = snapshots
    return touched_ids[0] if len(touched_ids) == 1 else None


def _event_audit(session, record, event_type, action, actor_id, note=None, data=None):
    event_data = data or {}
    record.events.append(TransferEvent(event_type=event_type, actor_id=actor_id, notes=note, event_data=event_data))
    session.add(AuditEvent(actor_id=actor_id, action=action, entity_type="transfer", entity_id=str(record.id),
                           incident_id=record.incident_id, warehouse_id=record.destination_warehouse_id,
                           after_data={"status": record.status, **event_data, **({"note": note} if note else {})}))
    # Populate the database-generated event timestamp before serialization.
    session.flush()


def transfer_json(record: TransferRequestRecord):
    return {"id": str(record.id), "transfer_code": record.transfer_code, "incident_id": str(record.incident_id) if record.incident_id else None,
            "destination_warehouse_id": str(record.destination_warehouse_id), "status": record.status,
            "requested_by": str(record.requested_by) if record.requested_by else None,
            "approved_by": str(record.approved_by) if record.approved_by else None,
            "rejection_reason": record.rejection_reason, "created_at": record.created_at.isoformat() if record.created_at else None,
            "lines": [{"id": str(line.id), "source_warehouse_id": str(line.source_warehouse_id), "item_id": str(line.item_id),
                       "requested_quantity": str(line.requested_quantity), "proposed_quantity": format(line.proposed_quantity, ".3f"),
                       "approved_quantity": str(line.approved_quantity) if line.approved_quantity is not None else None,
                       "dispatched_quantity": str(line.dispatched_quantity or 0),
                       "received_quantity": str(sum((Decimal(receipt.received_quantity) for receipt in line.receipts), Decimal(0))),
                       "damaged_quantity": format(sum((Decimal(receipt.damaged_quantity) for receipt in line.receipts), Decimal(0)), ".3f"),
                       "in_transit_quantity": str(max(Decimal(0), Decimal(line.dispatched_quantity or 0) - sum((Decimal(receipt.received_quantity) for receipt in line.receipts), Decimal(0)))),
                       "receipts": [{"id": str(receipt.id), "received_quantity": str(receipt.received_quantity),
                                     "damaged_quantity": str(receipt.damaged_quantity),
                                     "condition_notes": receipt.condition_notes,
                                     "receipt_reference": receipt.receipt_reference,
                                     "received_at": receipt.received_at.isoformat() if receipt.received_at else None}
                                    for receipt in line.receipts],
                       "unit_cost_estimate": str(line.unit_cost_estimate) if line.unit_cost_estimate is not None else None,
                       "explanation": line.explanation} for line in record.lines],
            "events": [{"type": event.event_type, "occurred_at": event.occurred_at.isoformat(), "notes": event.notes} for event in record.events]}
