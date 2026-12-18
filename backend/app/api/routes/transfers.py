from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.db.dependencies import get_db
from app.db.models import TransferRequestRecord
from app.models.schemas import TransferCreate, TransferDecision, TransferReceiptInput, TransferReject
from app.services.transfers import (create_transfer, decide_transfer, dispatch_transfer,
                                    receive_transfer, submit_transfer, transfer_json)

router = APIRouter(prefix="/transfers", tags=["Transfers"])
LOGISTICS = ("ADMINISTRATOR", "LOGISTICS_OFFICER")


@router.get("")
def list_transfers(status: str | None = Query(default=None), limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                   _user=Depends(get_current_user), db: Session = Depends(get_db)):
    query = select(TransferRequestRecord).order_by(TransferRequestRecord.created_at.desc()).offset(offset).limit(limit)
    if status:
        query = query.where(TransferRequestRecord.status == status.upper())
    return [transfer_json(row) for row in db.scalars(query).all()]


@router.post("", status_code=201)
def post_transfer(payload: TransferCreate, user=Depends(require_roles(*LOGISTICS)), db: Session = Depends(get_db)):
    return create_transfer(db, payload, user.id)


@router.get("/{transfer_id}")
def get_transfer(transfer_id: UUID, _user=Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(TransferRequestRecord, transfer_id)
    if not row:
        raise HTTPException(404, "Transfer request not found")
    return transfer_json(row)


@router.post("/{transfer_id}/submit")
def submit(transfer_id: UUID, payload: TransferDecision = TransferDecision(), user=Depends(require_roles(*LOGISTICS)), db: Session = Depends(get_db)):
    return submit_transfer(db, transfer_id, user.id, payload.note)


@router.post("/{transfer_id}/approve")
def approve(transfer_id: UUID, payload: TransferDecision = TransferDecision(), user=Depends(require_roles("ADMINISTRATOR", "INCIDENT_OFFICER")), db: Session = Depends(get_db)):
    return decide_transfer(db, transfer_id, True, user.id, payload.note)


@router.post("/{transfer_id}/reject")
def reject(transfer_id: UUID, payload: TransferReject, user=Depends(require_roles("ADMINISTRATOR", "INCIDENT_OFFICER")), db: Session = Depends(get_db)):
    return decide_transfer(db, transfer_id, False, user.id, payload.reason)


@router.post("/{transfer_id}/dispatch")
def dispatch(transfer_id: UUID, payload: TransferDecision = TransferDecision(), user=Depends(require_roles(*LOGISTICS)), db: Session = Depends(get_db)):
    return dispatch_transfer(db, transfer_id, user.id, payload.note)


@router.post("/{transfer_id}/receive")
def receive(transfer_id: UUID, payload: TransferReceiptInput, user=Depends(require_roles("ADMINISTRATOR", "LOGISTICS_OFFICER")), db: Session = Depends(get_db)):
    return receive_transfer(db, transfer_id, payload, user.id)
