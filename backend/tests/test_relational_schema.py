from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import re

from sqlalchemy.orm import configure_mappers

from app.db.models import Base
from app.db.migration_safety import (
    INITIAL_APPLICATION_TABLES,
    include_autogenerate_object,
)
from app.services.inventory import fefo_plan, usable_quantity
from app.services.logic import shortage_prediction


def test_all_relational_tables_and_mappers_register():
    configure_mappers()
    expected = {
        "users", "roles", "user_roles", "incidents", "incident_assessments", "incident_events",
        "warehouses", "equipment", "maintenance_records", "inventory_items", "inventory_balances",
        "inventory_batches", "stock_movements", "consumption_records", "shortage_calculations",
        "demand_forecasts", "maintenance_predictions", "transfer_requests", "transfer_lines",
        "transfer_events", "transfer_receipts", "audit_events", "attachments", "report_records",
    }
    assert set(Base.metadata.tables) == expected
    assert INITIAL_APPLICATION_TABLES == expected


def test_initial_migration_is_limited_to_application_tables_and_preserves_postgis():
    migration_path = (
        Path(__file__).resolve().parents[1]
        / "alembic"
        / "versions"
        / "0001_initial_relational_schema.py"
    )
    migration_source = migration_path.read_text(encoding="utf-8")
    created_tables = set(re.findall(r"CREATE TABLE\s+([a-z_]+)", migration_source))
    dropped_tables = set(re.findall(r"op\.drop_table\(['\"]([a-z_]+)['\"]\)", migration_source))

    assert created_tables == INITIAL_APPLICATION_TABLES
    assert dropped_tables == INITIAL_APPLICATION_TABLES
    assert "tablename IN :application_tables" in migration_source
    assert "sorted(INITIAL_APPLICATION_TABLES)" in migration_source
    assert "CREATE EXTENSION IF NOT EXISTS postgis" in migration_source
    assert "DROP TABLE spatial_ref_sys" not in migration_source
    assert "DROP EXTENSION postgis" not in migration_source
    assert include_autogenerate_object(
        "spatial_ref_sys",
        "table",
        INITIAL_APPLICATION_TABLES,
    ) is False
    assert include_autogenerate_object(
        "users",
        "table",
        INITIAL_APPLICATION_TABLES,
    ) is True


def test_shortage_example_is_target_of_80_and_gap_of_60():
    result = shortage_prediction(current_stock=20, average_daily_use=10, lead_time_days=3, minimum_stock=50)
    assert result["estimated_demand_during_lead_time"] == 30
    assert result["recommended_replenishment"] == 60


def test_inventory_availability_applies_reservations_minimum_and_expiry():
    today = date.today()
    stock = usable_quantity(Decimal(150), Decimal(5), Decimal(40), [
        (today + timedelta(days=2), Decimal(60)),
        (today - timedelta(days=1), Decimal(30)),
    ])
    assert stock == Decimal(20)


def test_fefo_orders_expiring_batches_and_skips_expired():
    today = date.today()
    batches = [
        {"id": "late", "expiry_date": today + timedelta(days=20), "quantity": 40},
        {"id": "expired", "expiry_date": today - timedelta(days=1), "quantity": 90},
        {"id": "early", "expiry_date": today + timedelta(days=5), "quantity": 30},
    ]
    plan = fefo_plan(batches, Decimal(45), today)
    assert [(batch["id"], qty) for batch, qty in plan] == [("early", Decimal(30)), ("late", Decimal(15))]
