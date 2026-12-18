import hashlib
import logging
import re
from uuid import UUID, uuid4

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.aws import s3_client
from app.db.models import Attachment, AuditEvent

logger = logging.getLogger(__name__)
MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
    "text/plain",
    "text/csv",
}


def save_attachment(db: Session, incident_id: UUID, uploaded_by: UUID | None, filename: str,
                    content_type: str, content: bytes) -> Attachment:
    if not settings.attachments_bucket:
        raise HTTPException(503, "S3 attachment storage is not configured.")
    if len(content) == 0:
        raise HTTPException(422, "Uploaded file is empty.")
    if len(content) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(413, "Attachment exceeds the 20 MB limit.")
    normalized_type = content_type.split(";", 1)[0].strip().lower()
    if normalized_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(415, "Unsupported attachment type. Upload PDF, JPEG, PNG, WebP, plain text or CSV.")
    signatures = {
        "application/pdf": content.startswith(b"%PDF-"),
        "image/jpeg": content.startswith(b"\xff\xd8\xff"),
        "image/png": content.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP",
    }
    if normalized_type in signatures and not signatures[normalized_type]:
        raise HTTPException(415, "Attachment content does not match its declared file type.")
    if normalized_type in {"text/plain", "text/csv"}:
        try:
            if b"\0" in content:
                raise ValueError("binary text")
            content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(415, "Text attachments must be valid UTF-8.") from None
        except ValueError:
            raise HTTPException(415, "Text attachments must be valid UTF-8.") from None
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", filename)[:180] or "attachment"
    key = f"incidents/{incident_id}/{uuid4().hex}-{safe_name}"
    checksum = hashlib.sha256(content).hexdigest()
    try:
        s3_client().put_object(
            Bucket=settings.attachments_bucket, Key=key, Body=content, ContentType=normalized_type,
            Metadata={"sha256": checksum},
        )
    except (BotoCoreError, ClientError) as exc:
        logger.warning("S3 attachment upload failed (%s)", type(exc).__name__)
        raise HTTPException(503, "S3 attachment upload failed. Check bucket access and AWS configuration.") from None
    record = Attachment(incident_id=incident_id, uploaded_by=uploaded_by, s3_bucket=settings.attachments_bucket,
                        s3_key=key, original_filename=filename[:255], content_type=content_type[:160],
                        file_size_bytes=len(content), checksum_sha256=checksum)
    try:
        db.add(record)
        db.flush()
        db.add(AuditEvent(actor_id=uploaded_by, action="attachment.uploaded", entity_type="attachment",
                          entity_id=str(record.id), incident_id=incident_id,
                          after_data={"s3_key": key, "sha256": checksum, "size": len(content)}))
        db.flush()
        db.commit()
        return record
    except Exception:
        db.rollback()
        try:
            s3_client().delete_object(Bucket=settings.attachments_bucket, Key=key)
        except Exception:
            logger.exception("Could not remove S3 object after metadata transaction failed: %s", key)
        raise
