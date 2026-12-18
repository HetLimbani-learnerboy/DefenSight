import pytest
from types import SimpleNamespace
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.repositories import store
from app.api.routes import optimization
from app.models.schemas import TransferRequest


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "storage_mode", "memory")
    monkeypatch.setattr(store, "_MEMORY", {"incidents": [], "equipment": [], "inventory": [], "audit": []})
    return TestClient(app)


def request(capacity, reserve=40):
    return {"item_name": "Medical Kit", "source_warehouse": "WH-B", "destination_warehouse": "WH-A",
            "source_quantity": 150, "destination_quantity": 20, "destination_required": 80,
            "minimum_reserve": reserve, "transport_capacity": capacity}


def test_capacity_and_reserve_recommendations_are_projections(client):
    capacity_45 = client.post("/api/optimization/recommend", json=request(45))
    assert capacity_45.status_code == 200
    assert capacity_45.json()["recommended_quantity"] == 45
    assert capacity_45.json()["source_remaining"] == 105
    assert capacity_45.json()["destination_after_transfer"] == 65
    assert capacity_45.json()["limiting_constraint"] == "transport_capacity"
    assert 80 - capacity_45.json()["destination_after_transfer"] == 15

    capacity_60 = client.post("/api/optimization/recommend", json=request(60))
    assert capacity_60.status_code == 200
    assert capacity_60.json()["recommended_quantity"] == 60
    assert capacity_60.json()["source_remaining"] == 90
    assert capacity_60.json()["destination_after_transfer"] == 80
    assert capacity_60.json()["limiting_constraint"] == "destination_target, transport_capacity"

    no_surplus = client.post("/api/optimization/recommend", json=request(60, reserve=150))
    assert no_surplus.status_code == 422
    assert len(client.get("/api/audit").json()) == 2


def test_recommendation_requires_positive_capacity(client):
    assert client.post("/api/optimization/recommend", json=request(0)).status_code == 422


class _FakeSession:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.added = []

    def scalar(self, _query):
        return next(self.rows)

    def add(self, row):
        self.added.append(row)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class _FakeFactory:
    def __init__(self, session):
        self.session = session

    def begin(self):
        return self.session


def _db_balance(quantity, reserve):
    return SimpleNamespace(
        id=f"balance-{quantity}",
        batches=[],
        quantity_on_hand=quantity,
        reserved_quantity=0,
        minimum_reserve=reserve,
        item=SimpleNamespace(is_perishable=False, name="Medical Kit"),
        warehouse=SimpleNamespace(code="WH-A" if quantity == 20 else "WH-B"),
    )


def _recommendation_request(capacity):
    # Deliberately stale caller stock values: PostgreSQL mode must use records.
    return TransferRequest(item_name="Medical Kit", source_warehouse="WH-B", destination_warehouse="WH-A",
                           source_quantity=1, destination_quantity=999, destination_required=80,
                           minimum_reserve=0, transport_capacity=capacity)


@pytest.mark.parametrize(
    ("capacity", "reserve", "expected_quantity", "source_after", "destination_after"),
    [(45, 40, 45, 105, 65), (60, 40, 60, 90, 80)],
)
def test_postgres_recommendation_uses_database_balances_without_mutating_them(
    monkeypatch, capacity, reserve, expected_quantity, source_after, destination_after
):
    monkeypatch.setattr(settings, "storage_mode", "postgres")
    source = _db_balance(150, reserve)
    destination = _db_balance(20, 50)
    session = _FakeSession([
        SimpleNamespace(id="item", name="Medical Kit"),
        SimpleNamespace(id="source", code="WH-B"),
        SimpleNamespace(id="destination", code="WH-A"),
        source,
        destination,
    ])
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: _FakeFactory(session))

    result = optimization.recommend_transfer(_recommendation_request(capacity), _user=None)

    assert result["recommended_quantity"] == expected_quantity
    assert result["source_remaining"] == source_after
    assert result["destination_after_transfer"] == destination_after
    assert "transport_capacity" in result["limiting_constraint"]
    assert f"limited to {expected_quantity} by" in result["reason"]
    assert session.added[0].after_data == {**result, "projection_only": True}
    assert source.quantity_on_hand == 150
    assert destination.quantity_on_hand == 20
    assert len(session.added) == 1


def test_postgres_recommendation_rejects_reserve_that_leaves_no_surplus(monkeypatch):
    monkeypatch.setattr(settings, "storage_mode", "postgres")
    session = _FakeSession([
        SimpleNamespace(id="item", name="Medical Kit"),
        SimpleNamespace(id="source", code="WH-B"),
        SimpleNamespace(id="destination", code="WH-A"),
        _db_balance(150, 150),
        _db_balance(20, 50),
    ])
    monkeypatch.setattr("app.db.session.get_session_factory", lambda: _FakeFactory(session))

    with pytest.raises(HTTPException) as error:
        optimization.recommend_transfer(_recommendation_request(60), _user=None)

    assert error.value.status_code == 422

