from fastapi import APIRouter, HTTPException
from app.models.schemas import IncidentCreate
from app.repositories.store import list_records, create_record, get_record, add_audit

router = APIRouter(prefix="/incidents", tags=["Incidents"])

@router.get("")
def list_incidents():
    return list_records("incidents")

@router.post("", status_code=201)
def create_incident(payload: IncidentCreate):
    item = create_record("incidents", payload.model_dump())
    add_audit("incident.created", "incident", item["id"], item["title"])
    return item

@router.get("/{incident_id}")
def incident_detail(incident_id: str):
    item = get_record("incidents", incident_id)
    if not item:
        raise HTTPException(404, "Incident not found")
    return item
