from fastapi import APIRouter, HTTPException
from app.models.schemas import IncidentCreate, AssessmentCreate, utc_now
from app.repositories.store import list_records, create_record, get_record, add_audit, append_assessment

router = APIRouter(prefix="/incidents", tags=["Incidents"])

@router.get("")
def list_incidents():
    return list_records("incidents")

@router.post("", status_code=201)
def create_incident(payload: IncidentCreate):
    data = payload.model_dump()
    data["history"] = [{"timestamp": utc_now(), "assessment_status": payload.assessment_status,
                        "note": "Incident registered", "kind": "registration"}]
    from app.core.config import settings
    if settings.storage_mode == "aws":
        from decimal import Decimal
        for key in ("latitude", "longitude"):
            data[key] = Decimal(str(data[key]))
    item = create_record("incidents", data)
    add_audit("incident.created", "incident", item["id"], item["title"])
    return item

@router.post("/{incident_id}/assessments", status_code=201)
def record_assessment(incident_id: str, payload: AssessmentCreate):
    event = {"timestamp": utc_now(), "kind": "assessment",
             "assessment_status": payload.assessment_status, "note": payload.note.strip()}
    item = append_assessment(incident_id, event, payload.revision)
    if not item:
        if not get_record("incidents", incident_id):
            raise HTTPException(404, "Incident not found")
        raise HTTPException(409, "Assessment changed. Refresh and review the latest history before saving.")
    add_audit("incident.assessed", "incident", incident_id, payload.assessment_status)
    return item

@router.get("/{incident_id}")
def incident_detail(incident_id: str):
    item = get_record("incidents", incident_id)
    if not item:
        raise HTTPException(404, "Incident not found")
    return item
