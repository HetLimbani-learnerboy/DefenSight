from fastapi import APIRouter
from app.models.schemas import InventoryCreate
from app.repositories.store import list_records, create_record, add_audit

router = APIRouter(prefix="/inventory", tags=["Inventory"])

@router.get("")
def list_inventory():
    return list_records("inventory")

@router.post("", status_code=201)
def create_inventory(payload: InventoryCreate):
    item = create_record("inventory", payload.model_dump())
    add_audit("inventory.created", "inventory", item["id"], item["item_name"])
    return item
