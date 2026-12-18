from fastapi import APIRouter
from app.repositories.store import list_records

router = APIRouter(prefix="/audit", tags=["Audit"])

@router.get("")
def list_audit_events():
    return sorted(list_records("audit"), key=lambda x: x.get("timestamp", ""), reverse=True)
