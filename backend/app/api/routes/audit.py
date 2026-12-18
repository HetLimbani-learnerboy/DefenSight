from fastapi import APIRouter, Query
from app.repositories.store import list_records

router = APIRouter(prefix="/audit", tags=["Audit"])

@router.get("")
def list_audit_events(action: str | None = None, entity_type: str | None = None,
                      limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    return list_records("audit", limit, offset, {"action": action, "entity_type": entity_type})
