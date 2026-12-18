from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.db.dependencies import get_db
from app.db.models import Incident
from app.services.attachments import MAX_ATTACHMENT_BYTES, save_attachment

router = APIRouter(prefix="/incidents", tags=["Attachments"])


@router.post("/{incident_id}/attachments", status_code=201)
async def upload_incident_attachment(incident_id: UUID, file: UploadFile = File(...),
                                     user=Depends(require_roles("ADMINISTRATOR", "INCIDENT_OFFICER")),
                                     db: Session = Depends(get_db)):
    if not db.get(Incident, incident_id):
        raise HTTPException(404, "Incident not found")
    content = await file.read(MAX_ATTACHMENT_BYTES + 1)
    record = save_attachment(db, incident_id, user.id, file.filename or "attachment",
                             file.content_type or "application/octet-stream", content)
    return {"id": str(record.id), "incident_id": str(record.incident_id), "filename": record.original_filename,
            "content_type": record.content_type, "file_size_bytes": record.file_size_bytes,
            "checksum_sha256": record.checksum_sha256}
