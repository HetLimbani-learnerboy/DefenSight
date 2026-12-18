from fastapi import APIRouter
from app.models.schemas import EquipmentCreate
from app.repositories.store import list_records, create_record, add_audit

router = APIRouter(prefix="/equipment", tags=["Equipment"])

@router.get("")
def list_equipment():
    return list_records("equipment")

@router.post("", status_code=201)
def create_equipment(payload: EquipmentCreate):
    item = create_record("equipment", payload.model_dump())
    add_audit("equipment.created", "equipment", item["id"], item["name"])
    return item
