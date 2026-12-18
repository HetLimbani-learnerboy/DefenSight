from datetime import datetime, timezone
from uuid import uuid4
from app.core.config import settings
from app.core.aws import dynamodb_table

_MEMORY = {"incidents": [], "equipment": [], "inventory": [], "audit": []}

TABLES = {
    "incidents": settings.incidents_table,
    "equipment": settings.equipment_table,
    "inventory": settings.inventory_table,
    "audit": settings.audit_table,
}

def _table(collection):
    return dynamodb_table(TABLES[collection])

def list_records(collection):
    if settings.storage_mode != "aws":
        return list(_MEMORY[collection])
    response = _table(collection).scan()
    return response.get("Items", [])

def get_record(collection, record_id):
    if settings.storage_mode != "aws":
        return next((x for x in _MEMORY[collection] if x["id"] == record_id), None)
    response = _table(collection).get_item(Key={"id": record_id})
    return response.get("Item")

def create_record(collection, data):
    item = {"id": str(uuid4()), **data}
    if settings.storage_mode != "aws":
        _MEMORY[collection].append(item)
    else:
        _table(collection).put_item(Item=item)
    return item

def add_audit(action, entity_type, entity_id, details=""):
    event = {
        "id": str(uuid4()),
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "details": details,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if settings.storage_mode != "aws":
        _MEMORY["audit"].append(event)
    else:
        _table("audit").put_item(Item=event)
    return event
