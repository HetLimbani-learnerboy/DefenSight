from datetime import date, timedelta
from types import SimpleNamespace

from app.core.config import Settings
from app.db.models import User, UserRole
from app.repositories.store import _inventory_json
from sqlalchemy.orm import selectinload
from pydantic import ValidationError
import pytest
from app.models.schemas import InventoryCreate, TransferReceiptInput, WarehouseCreate
from app.services.attachments import save_attachment
from app.services import reports
from fastapi import HTTPException


def test_remote_postgres_configuration_enforces_tls_without_printing_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("STORAGE_MODE", "postgres")
    configured = Settings(
        _env_file=None,
        storage_mode="postgres",
        db_host="db.example.amazonaws.com",
        db_port=5432,
        db_name="defensight_test",
        db_user="demo_user",
        db_password="test-only-password",
    )

    assert "sslmode=require" in configured.database_url
    assert configured.db_pool_size == 5
    assert "test-only-password" not in repr(configured)


@pytest.mark.parametrize("mode,expected", [("disable", "require"), ("verify-full", "verify-full"), ("verify-ca", "verify-ca")])
def test_remote_url_preserves_credentials_and_certificate_checks(monkeypatch, mode, expected):
    from sqlalchemy.engine import make_url

    monkeypatch.setenv("STORAGE_MODE", "postgres")
    monkeypatch.setenv("DATABASE_URL", f"postgresql+psycopg://demo:test%40only@db.example.com/demo?sslmode={mode}")
    url = make_url(Settings(_env_file=None).database_url)
    assert url.password == "test@only"
    assert url.query["sslmode"] == expected


def test_local_postgres_configuration_uses_psycopg_and_no_required_tls(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("STORAGE_MODE", "postgres")
    configured = Settings(
        _env_file=None,
        storage_mode="postgres",
        db_host="localhost",
        db_name="defensight_test",
        db_user="demo_user",
        db_password="test-only-password",
    )

    assert configured.database_url.startswith("postgresql+psycopg://")
    assert "sslmode" not in configured.database_url


def test_inventory_serializer_handles_date_quantities_and_reserve():
    row = SimpleNamespace(
        batches=[SimpleNamespace(expiry_date=date.today() + timedelta(days=10), quantity_on_hand=20)],
        quantity_on_hand=20,
        reserved_quantity=0,
        minimum_reserve=50,
        item=SimpleNamespace(is_perishable=True, name="Medical Kit"),
        warehouse=SimpleNamespace(code="WH-A"),
        id="inventory-row-id",
    )

    assert _inventory_json(row) == {
        "id": "inventory-row-id",
        "warehouse_id": "WH-A",
        "item_name": "Medical Kit",
        "quantity": 20,
        "minimum_stock": 50,
        "expiry_date": (date.today() + timedelta(days=10)).isoformat(),
    }


def test_sqlalchemy_relationship_loading_uses_mapped_attributes():
    option = selectinload(User.role_links).selectinload(UserRole.role)
    assert option is not None


def test_invalid_inventory_date_and_unpaired_warehouse_coordinates_are_rejected():
    with pytest.raises(ValidationError):
        InventoryCreate(warehouse_id="WH-A", item_name="Medical Kit", quantity=1, expiry_date="not-a-date")
    with pytest.raises(ValidationError):
        WarehouseCreate(code="WH-X", name="Fictional Depot", latitude=10.0)


def test_attachment_validation_rejects_forged_content_type(monkeypatch):
    monkeypatch.setattr("app.core.config.settings.s3_bucket_name", "test-bucket")
    with pytest.raises(HTTPException) as error:
        save_attachment(None, "incident-id", None, "fake.pdf", "application/pdf", b"plain text")
    assert error.value.status_code == 415


def test_transfer_receipt_damage_cannot_exceed_received_quantity():
    with pytest.raises(ValidationError):
        TransferReceiptInput(transfer_line_id="99999999-9999-4999-8999-999999999999",
                             received_quantity=2, damaged_quantity=3,
                             idempotency_key="receipt-test-key")


def test_csv_report_upload_is_explicit_and_persists_audit_metadata(monkeypatch):
    class FakeS3:
        def __init__(self):
            self.upload = None

        def put_object(self, **values):
            self.upload = values

    class FakeDb:
        def __init__(self):
            self.rows = []
            self.committed = False

        def add(self, row):
            self.rows.append(row)

        def flush(self):
            pass

        def commit(self):
            self.committed = True

        def rollback(self):
            pass

    client = FakeS3()
    db = FakeDb()
    monkeypatch.setattr("app.core.config.settings.s3_bucket_name", "fictional-test-bucket")
    monkeypatch.setattr(reports, "s3_client", lambda: client)
    monkeypatch.setattr(reports, "_rows", lambda *_args: [{"title": "=SUM(A1:A2)", "count": 3}])

    result = reports.export_report(db, reports.ReportExportCreate(report_type="incidents"), None)

    assert result["row_count"] == 1
    assert client.upload["Bucket"] == "fictional-test-bucket"
    assert b"'=SUM(A1:A2)" in client.upload["Body"]
    assert db.committed
    assert len(db.rows) == 2
