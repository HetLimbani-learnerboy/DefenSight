from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import get_current_user, require_roles
from app.db.dependencies import get_db
from app.db.models import ReportRecord
from app.models.schemas import ReportExportCreate
from app.services.logic import dashboard_summary
from app.services.reports import export_report

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/summary")
def report_summary():
    return dashboard_summary()


@router.post("/export", status_code=201)
def create_report(payload: ReportExportCreate,
                  user=Depends(require_roles("ADMINISTRATOR", "INCIDENT_OFFICER", "LOGISTICS_OFFICER", "REVIEWER")),
                  db: Session = Depends(get_db)):
    return export_report(db, payload, user.id)


@router.get("/{report_id}")
def get_report(report_id: UUID, _user=Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(ReportRecord, report_id)
    if row is None:
        raise HTTPException(404, "Report not found.")
    return {"id": str(row.id), "report_type": row.report_type, "generated_by": str(row.generated_by) if row.generated_by else None,
            "s3_bucket": row.s3_bucket, "s3_key": row.s3_key, "filters": row.filters,
            "generated_at": row.generated_at.isoformat() if row.generated_at else None}
