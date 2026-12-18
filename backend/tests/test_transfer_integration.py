"""PostgreSQL transfer lifecycle; uses a uniquely named schema in a test DB only."""
import os
from uuid import UUID, uuid4
from urllib.parse import urlparse

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select, text, func
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import (AuditEvent, InventoryBalance, InventoryItem, Role, StockMovement,
                           TransferReceipt, User, UserRole, Warehouse)
from app.models.schemas import TransferCreate, TransferLineCreate, TransferReceiptInput
from app.services.transfers import create_transfer, decide_transfer, dispatch_transfer, receive_transfer, submit_transfer


def _test_url():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to an isolated PostgreSQL database with PostGIS")
    parsed = urlparse(url)
    name = parsed.path.rsplit("/", 1)[-1].lower()
    if "test" not in name:
        pytest.fail("TEST_DATABASE_URL database name must contain 'test'.")
    live_url = os.getenv("DATABASE_URL")
    if not live_url:
        pytest.fail("Export DATABASE_URL as a second safety check before enabling database tests.")
    live = urlparse(live_url)
    if (parsed.hostname, parsed.port, name) == (live.hostname, live.port, live.path.rsplit("/", 1)[-1].lower()):
        pytest.fail("TEST_DATABASE_URL must differ from DATABASE_URL.")
    return url.replace("postgresql://", "postgresql+psycopg://", 1)


@pytest.fixture
def pg_session():
    engine = create_engine(_test_url(), pool_pre_ping=True)
    schema = "test_transfer_" + uuid4().hex[:12]
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        connection.execute(text(f'SET search_path TO "{schema}", public'))
        Base.metadata.create_all(connection)
    connection = engine.connect()
    connection.execute(text(f'SET search_path TO "{schema}", public'))
    connection.commit()
    outer = connection.begin()
    session = Session(bind=connection, expire_on_commit=False)
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        if outer.is_active:
            outer.rollback()
        connection.close()
        with engine.begin() as cleanup:
            cleanup.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()


def test_transfer_approval_and_partial_receipt_are_atomic_and_idempotent(pg_session):
    db = pg_session
    user = User(email="logistics@example.test", full_name="Demo Logistics", cognito_sub="test-sub")
    logistics = Role(role_name="LOGISTICS_OFFICER", description="Test role")
    source_wh = Warehouse(code="WH-B", name="Test West")
    destination_wh = Warehouse(code="WH-A", name="Test Shelter")
    item = InventoryItem(sku="TEST-MEDKIT", name="Test Medical Kit", category="Medical", unit="kits")
    db.add_all([user, logistics, source_wh, destination_wh, item]); db.flush()
    db.add(UserRole(user_id=user.id, role_id=logistics.id))
    source = InventoryBalance(warehouse_id=source_wh.id, item_id=item.id, quantity_on_hand=150,
                             reserved_quantity=0, minimum_reserve=40)
    destination = InventoryBalance(warehouse_id=destination_wh.id, item_id=item.id, quantity_on_hand=20,
                                   reserved_quantity=0, minimum_reserve=50)
    db.add_all([source, destination]); db.flush()

    proposed = create_transfer(db, TransferCreate(destination_warehouse_id=destination_wh.id,
        idempotency_key="transfer-demo-key-001", lines=[TransferLineCreate(source_warehouse_id=source_wh.id,
        item_id=item.id, requested_quantity=60, transport_capacity=45)]), user.id)
    assert proposed["status"] == "PROPOSED"
    assert proposed["lines"][0]["proposed_quantity"] == "45.000"
    retried_proposal = create_transfer(db, TransferCreate(destination_warehouse_id=destination_wh.id,
        idempotency_key="transfer-demo-key-001", lines=[TransferLineCreate(source_warehouse_id=source_wh.id,
        item_id=item.id, requested_quantity=60, transport_capacity=45)]), user.id)
    assert retried_proposal["id"] == proposed["id"]
    db.refresh(source); db.refresh(destination)
    assert (source.quantity_on_hand, destination.quantity_on_hand) == (150, 20)

    transfer_id = UUID(proposed["id"])
    submit_transfer(db, transfer_id, user.id)
    decide_transfer(db, transfer_id, True, user.id)
    dispatch_transfer(db, transfer_id, user.id)
    db.refresh(source); db.refresh(destination)
    assert (source.quantity_on_hand, destination.quantity_on_hand) == (105, 20)
    line_id = UUID(proposed["lines"][0]["id"])

    first_receipt = TransferReceiptInput(transfer_line_id=line_id, received_quantity=20, damaged_quantity=5,
                                         idempotency_key="receipt-demo-key-001")
    partial = receive_transfer(db, transfer_id, first_receipt, user.id)
    assert partial["status"] == "PARTIALLY_RECEIVED"
    db.refresh(source); db.refresh(destination)
    assert (source.quantity_on_hand, destination.quantity_on_hand) == (105, 35)
    duplicate = receive_transfer(db, transfer_id, first_receipt, user.id)
    assert duplicate["status"] == "PARTIALLY_RECEIVED"
    db.refresh(source); db.refresh(destination)
    assert (source.quantity_on_hand, destination.quantity_on_hand) == (105, 35)

    completed = receive_transfer(db, transfer_id, TransferReceiptInput(transfer_line_id=line_id,
        received_quantity=25, idempotency_key="receipt-demo-key-002"), user.id)
    assert completed["status"] == "COMPLETED"
    db.refresh(source); db.refresh(destination)
    assert (source.quantity_on_hand, destination.quantity_on_hand) == (105, 60)
    assert completed["lines"][0]["damaged_quantity"] == "5.000"
    assert db.scalar(select(func.count(TransferReceipt.id))) == 2
    assert db.scalar(select(func.count(StockMovement.id))) == 3
    assert db.scalar(select(func.count(AuditEvent.id))) == 6

    rejected = create_transfer(db, TransferCreate(destination_warehouse_id=destination_wh.id,
        idempotency_key="transfer-demo-key-002", lines=[TransferLineCreate(source_warehouse_id=source_wh.id,
        item_id=item.id, requested_quantity=10, transport_capacity=10)]), user.id)
    rejected_id = UUID(rejected["id"])
    submit_transfer(db, rejected_id, user.id)
    result = decide_transfer(db, rejected_id, False, user.id, "Keep the remaining source stock for local demand.")
    assert result["status"] == "REJECTED"
    db.refresh(source); db.refresh(destination)
    # Rejection moves nothing. Only 40 of the 45 delivered kits were usable.
    assert (source.quantity_on_hand, destination.quantity_on_hand) == (105, 60)
    assert db.scalar(select(func.count(StockMovement.id))) == 3


def test_transfer_reserve_constraint_rejects_infeasible_proposal_atomically(pg_session):
    db = pg_session
    source_wh = Warehouse(code="WH-B", name="Test West")
    destination_wh = Warehouse(code="WH-A", name="Test Shelter")
    item = InventoryItem(sku="TEST-RESERVE", name="Reserve Test Kit", category="Medical", unit="kits")
    db.add_all([source_wh, destination_wh, item]); db.flush()
    source = InventoryBalance(warehouse_id=source_wh.id, item_id=item.id, quantity_on_hand=150,
                              reserved_quantity=0, minimum_reserve=150)
    db.add(source); db.flush()
    with pytest.raises(HTTPException) as error:
        create_transfer(db, TransferCreate(destination_warehouse_id=destination_wh.id,
            idempotency_key="transfer-reserve-test-001", lines=[TransferLineCreate(source_warehouse_id=source_wh.id,
            item_id=item.id, requested_quantity=60, transport_capacity=60)]))
    assert error.value.status_code == 422
    db.rollback()
    assert db.scalar(select(func.count(StockMovement.id))) == 0
