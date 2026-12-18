"""Idempotently load fictional demonstration records into PostgreSQL."""
from datetime import datetime, timedelta, timezone, date
from decimal import Decimal
from sqlalchemy import select

from app.core.config import settings
from app.db.models import (AuditEvent, ConsumptionRecord, Equipment, Incident, IncidentAssessment,
                           IncidentEvent, InventoryBalance, InventoryBatch, InventoryItem, MaintenanceRecord,
                           Role, StockMovement, User, UserRole, Warehouse)
from app.db.session import get_session_factory


def seed_demo():
    if settings.storage_mode != "postgres":
        raise RuntimeError("The relational demonstration seed requires STORAGE_MODE=postgres.")
    with get_session_factory().begin() as db:
        roles = {
            "ADMINISTRATOR": "Manages system configuration and access.",
            "INCIDENT_OFFICER": "Registers and assesses incident reports.",
            "LOGISTICS_OFFICER": "Reviews supply and transfer decisions.",
            "MAINTENANCE_OFFICER": "Maintains equipment history.",
            "REVIEWER": "Reviews read-only incident and resource records.",
        }
        for name, description in roles.items():
            if not db.scalar(select(Role.id).where(Role.role_name == name)):
                db.add(Role(role_name=name, description=description))
        db.flush()
        role_rows = {role.role_name: role for role in db.scalars(select(Role)).all()}
        dev_users = {
            "ADMINISTRATOR": ("admin@example.test", "Fictional Development Administrator"),
            "INCIDENT_OFFICER": ("incident.officer@example.test", "Fictional Development Incident Officer"),
            "LOGISTICS_OFFICER": ("warehouse.manager@example.test", "Fictional Development Warehouse Manager"),
            "MAINTENANCE_OFFICER": ("maintenance@example.test", "Fictional Development Maintenance Officer"),
            "REVIEWER": ("reviewer@example.test", "Fictional Development Reviewer"),
        }
        for role_name, (email, full_name) in dev_users.items():
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(email=email, full_name=full_name, is_active=True)
                db.add(user); db.flush()
            if not db.scalar(select(UserRole.user_id).where(UserRole.user_id == user.id,
                                                              UserRole.role_id == role_rows[role_name].id)):
                db.add(UserRole(user_id=user.id, role_id=role_rows[role_name].id))
        warehouses = {}
        for code, name, lat, lon, address in [
            ("WH-A", "North Shelter", 30.32, 78.03, "Fictional North shelter"),
            ("WH-B", "West Depot", 30.35, 78.00, "Fictional West depot"),
            ("WH-C", "East Depot", 30.30, 78.08, "Fictional East depot"),
        ]:
            row = db.scalar(select(Warehouse).where(Warehouse.code == code))
            if not row:
                row = Warehouse(code=code, name=name, address=address, latitude=lat, longitude=lon)
                db.add(row); db.flush(); row.location = f"SRID=4326;POINT({lon} {lat})"
            warehouses[code] = row
        item = db.scalar(select(InventoryItem).where(InventoryItem.sku == "DEMO-MEDICAL-KIT")) or db.scalar(
            select(InventoryItem).where(InventoryItem.name.ilike("Medical Kit")))
        if not item:
            item = InventoryItem(sku="DEMO-MEDICAL-KIT", name="Medical Kit", category="Medical Supplies",
                                 unit="kits", description="Fictional demonstration inventory item.", is_perishable=True)
            db.add(item); db.flush()
        for code, qty, reserve, expiry in [
            ("WH-A", 20, 50, date(2027, 6, 30)),
            ("WH-B", 150, 40, date(2027, 12, 31)),
            ("WH-C", 90, 30, date(2027, 9, 30)),
        ]:
            balance = db.scalar(select(InventoryBalance).where(InventoryBalance.warehouse_id == warehouses[code].id,
                                        InventoryBalance.item_id == item.id))
            if not balance:
                balance = InventoryBalance(warehouse_id=warehouses[code].id, item_id=item.id,
                                           quantity_on_hand=Decimal(qty), reserved_quantity=Decimal(0),
                                           minimum_reserve=Decimal(reserve))
                db.add(balance); db.flush()
                batch_no = f"DEMO-{code}-MED-01"
                db.add(InventoryBatch(balance_id=balance.id, batch_number=batch_no,
                                      quantity_on_hand=Decimal(qty), expiry_date=expiry,
                                      supplier_reference="DEMONSTRATION ONLY"))
                movement_key = f"demo-seed-receipt-{code}-medical-kit-v1"
                db.add(StockMovement(balance_id=balance.id, movement_type="RECEIPT", quantity_delta=Decimal(qty),
                                     reference_type="demo_seed", notes="Fictional demonstration opening balance.",
                                     idempotency_key=movement_key))
        other_items = [
            ("DEMO-BLANKET", "Blankets", "Shelter Supplies", "units", False, [("WH-A", 60, 25), ("WH-B", 120, 30), ("WH-C", 50, 20)]),
            ("DEMO-FOOD", "Food Packages", "Food Supplies", "packages", True, [("WH-A", 80, 30), ("WH-B", 240, 60), ("WH-C", 110, 35)]),
            ("DEMO-WATER", "Water Supplies", "Water", "litres", False, [("WH-A", 300, 100), ("WH-B", 500, 120), ("WH-C", 240, 80)]),
            ("DEMO-FIRST-AID", "First Aid Supplies", "Medical Supplies", "kits", True, [("WH-A", 35, 15), ("WH-B", 80, 20), ("WH-C", 45, 15)]),
        ]
        for sku, name, category, unit, perishable, warehouse_amounts in other_items:
            stock_item = db.scalar(select(InventoryItem).where(InventoryItem.sku == sku))
            if stock_item is None:
                stock_item = InventoryItem(sku=sku, name=name, category=category, unit=unit,
                                           description="Fictional demonstration inventory item.", is_perishable=perishable)
                db.add(stock_item); db.flush()
            for code, quantity, reserve in warehouse_amounts:
                balance = db.scalar(select(InventoryBalance).where(
                    InventoryBalance.warehouse_id == warehouses[code].id,
                    InventoryBalance.item_id == stock_item.id,
                ))
                if balance is None:
                    balance = InventoryBalance(warehouse_id=warehouses[code].id, item_id=stock_item.id,
                                               quantity_on_hand=Decimal(quantity), reserved_quantity=Decimal(0),
                                               minimum_reserve=Decimal(reserve))
                    db.add(balance); db.flush()
                    db.add(InventoryBatch(
                        balance_id=balance.id,
                        batch_number=f"DEMO-{code}-{sku}-01",
                        quantity_on_hand=Decimal(quantity),
                        expiry_date=date(2027, 12, 31) if perishable else None,
                        supplier_reference="DEMONSTRATION ONLY",
                    ))
                    db.add(StockMovement(
                        balance_id=balance.id, movement_type="RECEIPT", quantity_delta=Decimal(quantity),
                        reference_type="demo_seed", notes="Fictional demonstration opening balance.",
                        idempotency_key=f"demo-seed-receipt-{code}-{sku.lower()}-v1",
                    ))
        incidents = [
            ("DEMO-COLD-001", "Cold-wave delivery delay", "Weather", "Fictional cold wave delaying a shelter delivery.", "HIGH", "UNDER_REVIEW"),
            ("DEMO-ACCESS-002", "Shelter access inspection", "Transport", "Fictional road access report for workflow demonstration.", "MEDIUM", "REPORTED"),
        ]
        for code, title, category, description, severity, status in incidents:
            incident = db.scalar(select(Incident).where(Incident.incident_code == code))
            if not incident:
                incident = Incident(incident_code=code, title=title, category=category, description=description,
                                    severity=severity, status=status, latitude=Decimal("30.32"), longitude=Decimal("78.03"),
                                    location="SRID=4326;POINT(78.03 30.32)")
                db.add(incident); db.flush()
                assessment_status = "under_review" if status == "UNDER_REVIEW" else "unassessed"
                db.add(IncidentAssessment(incident_id=incident.id, revision=0, assessment_status=assessment_status,
                                          findings="Fictional demonstration record.", verification_status=assessment_status))
                db.add(IncidentEvent(incident_id=incident.id, event_type="incident.seeded", revision=0,
                                     details={"demonstration": True, "description": description}))
        for code, name, category, warehouse_code, condition, score in [
            ("DEMO-EQ-GEN-01", "Generator Demo 01", "Power support", "WH-A", "GOOD", 92),
            ("DEMO-EQ-GEN-02", "Generator Demo 02", "Power support", "WH-B", "IN_REPAIR", 43),
            ("DEMO-EQ-LGT-03", "Emergency Lighting Kit", "Emergency support", "WH-A", "FAIR", 68),
        ]:
            legacy_serial = {"DEMO-EQ-GEN-01":"DEMO-GEN-001", "DEMO-EQ-GEN-02":"DEMO-GEN-002",
                             "DEMO-EQ-LGT-03":"DEMO-LGT-003"}[code]
            equipment = db.scalar(select(Equipment).where(Equipment.equipment_code == code)) or db.scalar(
                select(Equipment).where(Equipment.serial_number == legacy_serial))
            if not equipment:
                equipment = Equipment(equipment_code=code, warehouse_id=warehouses[warehouse_code].id,
                                      name=name, category=category, serial_number=code, condition=condition,
                                      health_score=Decimal(score), operating_hours=Decimal("120"))
                db.add(equipment); db.flush()
            else:
                equipment.equipment_code = code
            if not db.scalar(select(MaintenanceRecord.id).where(MaintenanceRecord.equipment_id == equipment.id,
                                                                  MaintenanceRecord.maintenance_type == "DEMO_INSPECTION")):
                db.add(MaintenanceRecord(equipment_id=equipment.id, maintenance_type="DEMO_INSPECTION",
                                         description="Fictional demonstration inspection.", outcome="Recorded for sample workflow.",
                                         performed_at=datetime.now(timezone.utc) - timedelta(days=14), cost=Decimal("0")))
        warehouse_a = warehouses["WH-A"]
        for days_ago in range(1, 8):
            consumed_at = datetime.now(timezone.utc) - timedelta(days=days_ago)
            exists = db.scalar(select(ConsumptionRecord.id).where(ConsumptionRecord.warehouse_id == warehouse_a.id,
                       ConsumptionRecord.item_id == item.id, ConsumptionRecord.source == "DEMONSTRATION_SEED",
                       ConsumptionRecord.consumed_at >= consumed_at - timedelta(hours=12),
                       ConsumptionRecord.consumed_at <= consumed_at + timedelta(hours=12)))
            if not exists:
                db.add(ConsumptionRecord(warehouse_id=warehouse_a.id, item_id=item.id, quantity=Decimal(10),
                                         consumed_at=consumed_at, source="DEMONSTRATION_SEED",
                                         notes="Fictional ten-kit daily usage example."))
        for action, entity, label in [("demo.seeded", "workspace", "Fictional sample records loaded")]:
            if not db.scalar(select(AuditEvent.id).where(AuditEvent.action == action, AuditEvent.entity_id == label)):
                db.add(AuditEvent(action=action, entity_type=entity, entity_id=label,
                                  after_data={"demonstration": True}))
    print("Demonstration data is present: 3 warehouses, Medical Kit balances 20/150/90, 2 incidents, 3 equipment records, usage history and maintenance records.")


if __name__ == "__main__":
    seed_demo()
