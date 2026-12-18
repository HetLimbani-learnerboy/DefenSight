from datetime import date, datetime, timezone
from uuid import uuid4
from threading import Lock
from zoneinfo import ZoneInfo
from sqlalchemy import select, func

_assessment_lock = Lock()
from app.core.config import settings

_MEMORY = {"incidents": [], "equipment": [], "inventory": [], "audit": []}

def list_records(collection, limit=100, offset=0, filters=None):
    filters = filters or {}
    if settings.storage_mode == "memory":
        rows = list(_MEMORY[collection])
        for key, value in filters.items():
            if value is not None:
                rows = [row for row in rows if str(row.get(key, "")).lower() == str(value).lower()]
        return rows[offset:offset + limit]
    from app.db.models import Incident, Equipment, InventoryBalance, AuditEvent, Warehouse, InventoryItem
    from app.db.session import get_session_factory
    with get_session_factory()() as session:
        if collection == "incidents":
            query = select(Incident).order_by(Incident.created_at.desc())
            if filters.get("status"): query = query.where(Incident.status == str(filters["status"]).upper())
            if filters.get("severity"): query = query.where(Incident.severity == str(filters["severity"]).upper())
            return [_incident_json(x) for x in session.scalars(query.offset(offset).limit(limit)).all()]
        if collection == "equipment":
            query = select(Equipment).join(Warehouse).order_by(Equipment.created_at.desc())
            if filters.get("warehouse_id"): query = query.where(Warehouse.code == filters["warehouse_id"])
            if filters.get("condition"): query = query.where(Equipment.condition == str(filters["condition"]).upper())
            return [_equipment_json(x) for x in session.scalars(query.offset(offset).limit(limit)).all()]
        if collection == "inventory":
            query = select(InventoryBalance).join(Warehouse).join(InventoryItem).order_by(InventoryBalance.updated_at.desc())
            if filters.get("warehouse_id"): query = query.where(Warehouse.code == filters["warehouse_id"])
            if filters.get("item_name"): query = query.where(func.lower(InventoryItem.name) == str(filters["item_name"]).lower())
            return [_inventory_json(x) for x in session.scalars(query.offset(offset).limit(limit)).all()]
        if collection == "audit":
            query = select(AuditEvent).order_by(AuditEvent.occurred_at.desc())
            if filters.get("action"): query = query.where(AuditEvent.action == filters["action"])
            if filters.get("entity_type"): query = query.where(AuditEvent.entity_type == filters["entity_type"])
            return [_audit_json(x) for x in session.scalars(query.offset(offset).limit(limit)).all()]
        raise ValueError(f"Unknown collection: {collection}")

def get_record(collection, record_id):
    if settings.storage_mode == "memory":
        return next((x for x in _MEMORY[collection] if x["id"] == record_id), None)
    from uuid import UUID
    from app.db.models import Incident
    from app.db.session import get_session_factory
    if collection != "incidents":
        return next((record for record in list_records(collection) if record.get("id") == record_id), None)
    try:
        key = UUID(str(record_id))
    except (ValueError, TypeError):
        return None
    with get_session_factory()() as session:
        item = session.get(Incident, key)
        return _incident_json(item) if item else None

def create_record(collection, data, audit_action=None, actor_id=None):
    item = {"id": str(uuid4()), **data}
    if settings.storage_mode == "memory":
        _MEMORY[collection].append(item)
        if audit_action:
            entity_types = {"incidents":"incident", "equipment":"equipment", "inventory":"inventory"}
            add_audit(audit_action, entity_types.get(collection, collection), item["id"], item.get("title", item.get("name", item.get("item_name", ""))))
    else:
        return _create_postgres_record(collection, item, audit_action, actor_id)
    return item


def _create_postgres_record(collection, data, audit_action=None, actor_id=None):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from decimal import Decimal
    import re
    from app.db.models import (AuditEvent, Equipment, Incident, IncidentAssessment, IncidentEvent,
                               InventoryBalance, InventoryBatch, InventoryItem, StockMovement, Warehouse)
    from app.db.session import get_session_factory
    session = get_session_factory()()
    try:
        if collection == "incidents":
            status = data.get("assessment_status", "unassessed")
            status_map = {"unassessed": "REPORTED", "under_review": "UNDER_REVIEW", "verified": "VERIFIED"}
            row = Incident(incident_code="INC-" + uuid4().hex[:12].upper(), title=data["title"], category=data.get("category", "Infrastructure"),
                           description=data.get("description", ""), severity=data.get("severity", "medium").upper(), status=status_map.get(status, "REPORTED"),
                           latitude=data["latitude"], longitude=data["longitude"], current_revision=0, reported_by=actor_id)
            session.add(row); session.flush()
            row.location = f"SRID=4326;POINT({data['longitude']} {data['latitude']})"
            history = data.get("history", [])
            note = history[0].get("note", "Incident registered") if history else "Incident registered"
            session.add(IncidentAssessment(incident_id=row.id, revision=0, assessment_status=status, findings=note,
                                           verification_status=status, confidence=None))
            session.add(IncidentEvent(incident_id=row.id, event_type="incident.registered", revision=0, actor_id=actor_id, details={"note": note, "assessment_status": status}))
            session.flush(); result = _incident_json(row)
        elif collection == "equipment":
            warehouse = _warehouse_by_code(session, data["warehouse_id"])
            row = Equipment(equipment_code="EQ-" + uuid4().hex[:12].upper(), warehouse_id=warehouse.id,
                            name=data["name"], category=data["category"], serial_number=data.get("serial_number"),
                            condition={"healthy":"GOOD","monitor":"FAIR","maintenance":"IN_REPAIR","critical":"POOR"}.get(data.get("condition", "healthy"), "UNKNOWN"),
                            health_score=data.get("health_score", 100), operating_hours=0)
            session.add(row); session.flush(); result = _equipment_json(row)
        elif collection == "inventory":
            warehouse = _warehouse_by_code(session, data["warehouse_id"])
            name = data["item_name"].strip()
            item_row = session.scalar(select(InventoryItem).where(func.lower(InventoryItem.name) == name.lower()))
            if item_row is None:
                base_sku = re.sub(r"[^A-Z0-9]+", "-", name.upper()).strip("-")[:65] or "ITEM"
                sku = base_sku
                suffix = 2
                while session.scalar(select(InventoryItem.id).where(InventoryItem.sku == sku)):
                    sku = f"{base_sku[:65-len(str(suffix))-1]}-{suffix}"; suffix += 1
                item_row = InventoryItem(sku=sku, name=name, category="General", unit="units", is_perishable=bool(data.get("expiry_date")))
                session.add(item_row); session.flush()
            if item_row.is_perishable and not data.get("expiry_date"):
                from fastapi import HTTPException
                raise HTTPException(422, "An expiry date is required for perishable inventory.")
            balance = session.scalar(select(InventoryBalance).where(InventoryBalance.warehouse_id == warehouse.id, InventoryBalance.item_id == item_row.id).with_for_update())
            if balance is None:
                balance = InventoryBalance(warehouse_id=warehouse.id, item_id=item_row.id, quantity_on_hand=Decimal(0), minimum_reserve=Decimal(str(data.get("minimum_stock", 0))))
                session.add(balance); session.flush()
            delta = Decimal(str(data["quantity"]))
            balance.quantity_on_hand += delta
            balance.minimum_reserve = max(balance.minimum_reserve, Decimal(str(data.get("minimum_stock", 0))))
            item_row.is_perishable = item_row.is_perishable or bool(data.get("expiry_date"))
            if data.get("expiry_date"):
                session.add(InventoryBatch(balance_id=balance.id, batch_number="BATCH-" + uuid4().hex[:12].upper(), quantity_on_hand=Decimal(str(data["quantity"])), expiry_date=date.fromisoformat(data["expiry_date"])))
            session.add(StockMovement(balance_id=balance.id, movement_type="RECEIPT", quantity_delta=delta, performed_by=actor_id,
                                      reference_type="inventory_create", notes="Inventory API receipt.",
                                      idempotency_key="inventory-api-" + uuid4().hex))
            session.flush(); result = _inventory_json(balance)
        else:
            raise ValueError(f"Unsupported PostgreSQL record collection: {collection}")
        if audit_action:
            session.add(AuditEvent(action=audit_action, entity_type=collection[:-1] if collection.endswith("s") else collection,
                                   entity_id=str(result["id"]), actor_id=actor_id, after_data={"label": data.get("title", data.get("name", data.get("item_name", "")))}))
        session.commit()
        return result
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _warehouse_by_code(session, code):
    from app.db.models import Warehouse
    row = session.scalar(select(Warehouse).where(Warehouse.code == code))
    if row is None:
        row = Warehouse(code=code, name=code)
        session.add(row); session.flush()
    return row


def _incident_json(row):
    history = [{"timestamp": e.assessed_at.isoformat(), "assessment_status": e.assessment_status, "note": e.findings,
                "kind": "registration" if e.revision == 0 else "assessment"} for e in row.assessments]
    return {"id": str(row.id), "title": row.title, "category": row.category, "description": row.description,
            "latitude": float(row.latitude), "longitude": float(row.longitude), "severity": row.severity.lower(),
            "assessment_status": history[-1]["assessment_status"] if history else "unassessed",
            "revision": row.current_revision, "history": history}


def _equipment_json(row):
    return {"id": str(row.id), "name": row.name, "category": row.category, "warehouse_id": row.warehouse.code,
            "condition": {"GOOD":"healthy", "FAIR":"monitor", "IN_REPAIR":"maintenance", "POOR":"critical", "EXCELLENT":"healthy", "UNKNOWN":"monitor"}.get(row.condition, "monitor"),
            "health_score": float(row.health_score or 0), "serial_number": row.serial_number}


def _inventory_json(row):
    batches = list(row.batches)
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    eligible_batches = [batch for batch in batches if batch.expiry_date is None or batch.expiry_date >= today]
    batch_total = sum((batch.quantity_on_hand for batch in eligible_batches), start=0)
    available = max(0, row.quantity_on_hand - row.reserved_quantity)
    if batches or row.item.is_perishable:
        available = min(available, batch_total)
    expiries = [batch.expiry_date.isoformat() for batch in eligible_batches if batch.expiry_date]
    return {"id": str(row.id), "warehouse_id": row.warehouse.code, "item_name": row.item.name,
            "quantity": int(available), "minimum_stock": int(row.minimum_reserve),
            "expiry_date": min(expiries) if expiries else None}


def _audit_json(row):
    return {"id": str(row.id), "action": row.action, "entity_type": row.entity_type, "entity_id": row.entity_id,
            "details": row.after_data or {}, "timestamp": row.occurred_at.isoformat()}

def append_assessment(incident_id, event, revision, actor_id=None):
    """Compare and append so concurrent reviews cannot silently replace each other."""
    status = event["assessment_status"]
    if settings.storage_mode == "memory":
        with _assessment_lock:
            item = get_record("incidents", incident_id)
            if not item or item.get("revision", 0) != revision:
                return None
            item.update(assessment_status=status, revision=revision + 1,
                        history=[*item.get("history", []), event])
            add_audit("incident.assessed", "incident", incident_id, status)
            return item.copy()
    if settings.storage_mode == "postgres":
        from uuid import UUID
        from app.db.models import Incident, IncidentAssessment, IncidentEvent
        from app.db.session import get_session_factory
        try: key = UUID(incident_id)
        except ValueError: return None
        factory = get_session_factory()
        with factory.begin() as session:
            row = session.scalar(select(Incident).where(Incident.id == key).with_for_update())
            if not row or row.current_revision != revision:
                return None
            next_revision = revision + 1
            row.current_revision = next_revision
            row.status = {"under_review":"UNDER_REVIEW", "verified":"VERIFIED"}.get(event["assessment_status"], row.status)
            session.add(IncidentAssessment(incident_id=row.id, revision=next_revision, assessed_by=actor_id, assessment_status=event["assessment_status"],
                                           findings=event["note"], verification_status=event["assessment_status"]))
            session.add(IncidentEvent(incident_id=row.id, event_type="incident.assessed", revision=next_revision, actor_id=actor_id,
                                      details={"note": event["note"], "assessment_status": event["assessment_status"]}))
            session.add(__import__("app.db.models", fromlist=["AuditEvent"]).AuditEvent(action="incident.assessed", entity_type="incident",
                          entity_id=str(row.id), actor_id=actor_id, after_data={"assessment_status": event["assessment_status"]}))
        return get_record("incidents", incident_id)
    raise RuntimeError("Unsupported STORAGE_MODE. Choose postgres or memory.")

def add_audit(action, entity_type, entity_id, details="", actor_id=None):
    event = {
        "id": str(uuid4()),
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "details": details,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if settings.storage_mode == "memory":
        _MEMORY["audit"].append(event)
    else:
        from app.db.models import AuditEvent
        from app.db.session import get_session_factory
        with get_session_factory().begin() as session:
            session.add(AuditEvent(action=action, entity_type=entity_type, entity_id=str(entity_id), actor_id=actor_id,
                                   after_data={"details": details} if isinstance(details, str) else details))
    return event
