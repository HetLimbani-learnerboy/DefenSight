from datetime import datetime, timezone
from uuid import uuid4
from threading import Lock
from botocore.exceptions import ClientError

_assessment_lock = Lock()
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

def append_assessment(incident_id, event, revision):
    """Compare and append so concurrent reviews cannot silently replace each other."""
    status = event["assessment_status"]
    if settings.storage_mode != "aws":
        with _assessment_lock:
            item = get_record("incidents", incident_id)
            if not item or item.get("revision", 0) != revision:
                return None
            item.update(assessment_status=status, revision=revision + 1,
                        history=[*item.get("history", []), event])
            return item.copy()
    try:
        result = _table("incidents").update_item(
            Key={"id": incident_id},
            UpdateExpression="SET assessment_status=:s, revision=:next, #h=list_append(if_not_exists(#h,:empty),:events)",
            ConditionExpression="attribute_exists(id) AND " + (
                "attribute_not_exists(revision)" if revision == 0 else "revision=:rev"
            ),
            ExpressionAttributeNames={"#h": "history"},
            ExpressionAttributeValues={":s": status, ":next": revision + 1, ":empty": [],
                                       ":events": [event], **({":rev": revision} if revision else {})},
            ReturnValues="ALL_NEW",
        )
        return result["Attributes"]
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return None
        raise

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
