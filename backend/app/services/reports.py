"""Explicit CSV report generation stored in S3 with relational audit metadata."""

import csv
import io
import json
import logging
from uuid import UUID, uuid4

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.aws import s3_client
from app.core.config import settings
from app.db.models import (AuditEvent, Equipment, Incident, InventoryBalance, InventoryItem,
                           ReportRecord, TransferLine, TransferRequestRecord, Warehouse)
from app.models.schemas import ReportExportCreate
from app.repositories.store import _audit_json, _equipment_json, _incident_json, _inventory_json
from app.services.transfers import transfer_json

logger = logging.getLogger(__name__)


def _safe_csv_text(value: str) -> str:
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def _rows(db: Session, request: ReportExportCreate) -> list[dict]:
    filters = request.filters
    limit = request.limit
    kind = request.report_type
    if kind == "incidents":
        query = select(Incident).order_by(Incident.created_at.desc())
        if filters.get("status"):
            query = query.where(Incident.status == filters["status"].upper())
        if filters.get("severity"):
            query = query.where(Incident.severity == filters["severity"].upper())
        return [_incident_json(row) for row in db.scalars(query.limit(limit)).all()]
    if kind == "equipment":
        query = select(Equipment).join(Warehouse).options(selectinload(Equipment.warehouse)).order_by(Equipment.created_at.desc())
        if filters.get("warehouse_id"):
            query = query.where(Warehouse.code == filters["warehouse_id"])
        return [_equipment_json(row) for row in db.scalars(query.limit(limit)).all()]
    if kind == "inventory":
        options = (selectinload(InventoryBalance.batches), selectinload(InventoryBalance.warehouse),
                   selectinload(InventoryBalance.item))
        query = select(InventoryBalance).join(Warehouse).join(InventoryItem).options(*options).order_by(InventoryBalance.updated_at.desc())
        if filters.get("warehouse_id"):
            query = query.where(Warehouse.code == filters["warehouse_id"])
        if filters.get("item_name"):
            query = query.where(InventoryItem.name.ilike(filters["item_name"]))
        return [_inventory_json(row) for row in db.scalars(query.limit(limit)).all()]
    if kind == "transfers":
        query = select(TransferRequestRecord).options(
            selectinload(TransferRequestRecord.lines).selectinload(TransferLine.receipts),
            selectinload(TransferRequestRecord.events),
        ).order_by(TransferRequestRecord.created_at.desc())
        if filters.get("status"):
            query = query.where(TransferRequestRecord.status == filters["status"].upper())
        return [transfer_json(row) for row in db.scalars(query.limit(limit)).all()]
    query = select(AuditEvent).order_by(AuditEvent.occurred_at.desc())
    if filters.get("action"):
        query = query.where(AuditEvent.action == filters["action"])
    if filters.get("entity_type"):
        query = query.where(AuditEvent.entity_type == filters["entity_type"])
    return [_audit_json(row) for row in db.scalars(query.limit(limit)).all()]


def export_report(db: Session, request: ReportExportCreate, actor_id: UUID | None):
    bucket = settings.s3_bucket_name
    if not bucket:
        raise HTTPException(503, "S3 report storage is not configured.")
    rows = _rows(db, request)
    columns = sorted({key for row in rows for key in row}) or ["message"]
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({
            key: _safe_csv_text(value) if isinstance(value, str) else (
                value if isinstance(value, (int, float)) or value is None
                else _safe_csv_text(json.dumps(value, ensure_ascii=False, default=str))
            ) for key, value in row.items()
        })
    report_id = uuid4()
    key = f"reports/{report_id.hex}.csv"
    try:
        s3_client().put_object(Bucket=bucket, Key=key, Body=buffer.getvalue().encode("utf-8"),
                               ContentType="text/csv; charset=utf-8")
    except (BotoCoreError, ClientError) as exc:
        logger.warning("S3 report upload failed (%s)", type(exc).__name__)
        raise HTTPException(503, "S3 report upload failed. Check bucket access and AWS configuration.") from None

    record = ReportRecord(id=report_id, report_type=request.report_type, generated_by=actor_id,
                          s3_bucket=bucket, s3_key=key, filters=request.filters)
    try:
        db.add(record)
        db.flush()
        db.add(AuditEvent(actor_id=actor_id, action="report.generated", entity_type="report",
                          entity_id=str(report_id), after_data={"report_type": request.report_type,
                                                               "s3_key": key, "row_count": len(rows)}))
        db.commit()
    except Exception:
        db.rollback()
        try:
            s3_client().delete_object(Bucket=bucket, Key=key)
        except Exception:
            logger.exception("Could not remove S3 report after metadata transaction failed: %s", key)
        raise
    return {"id": str(report_id), "report_type": request.report_type, "row_count": len(rows),
            "s3_bucket": bucket, "s3_key": key}
