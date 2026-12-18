import json
from itertools import product

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.models.schemas import TransferRequest
from app.repositories import store
from app.services.logic import shortage_prediction, transfer_recommendation


SHORTAGE = "/api/predictions/shortage"
RECOMMEND = "/api/optimization/recommend"
INVENTORY = "/api/inventory"
AUDIT = "/api/audit"
ITEM = "Medical Kit"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "storage_mode", "memory")
    monkeypatch.setattr(store, "_MEMORY", {key: [] for key in store._MEMORY})
    monkeypatch.setattr("app.db.session.get_session_factory", pytest.fail)
    with TestClient(app) as api:
        assert readback(api, INVENTORY) == []
        assert readback(api, AUDIT) == []
        for warehouse, quantity, reserve in [
            ("WH-A", 20, 50), ("WH-B", 150, 40), ("WH-C", 90, 30),
        ]:
            response = api.post(INVENTORY, json={
                "warehouse_id": warehouse, "item_name": ITEM,
                "quantity": quantity, "minimum_stock": reserve,
            })
            assert response.status_code == 201
        yield api


def estimate(**changes):
    return {
        "item_name": ITEM, "current_stock": 20, "minimum_stock": 50,
        "average_daily_use": 10, "lead_time_days": 3, **changes,
    }


def proposal(**changes):
    return {
        "item_name": ITEM, "source_warehouse": "WH-B", "destination_warehouse": "WH-A",
        "source_quantity": 150, "minimum_reserve": 40, "destination_quantity": 20,
        "destination_required": 80, "transport_capacity": 60, **changes,
    }


def readback(client, path):
    response = client.get(path)
    assert response.status_code == 200
    return response.json()


def inventory(client):
    rows = readback(client, INVENTORY)
    assert {row["warehouse_id"]: row["quantity"] for row in rows} == {
        "WH-A": 20, "WH-B": 150, "WH-C": 90,
    }
    return rows


def submit(client, path, payload, *, rejection=False):
    """Compare independent API snapshots, even on retries and validation errors."""
    stock = inventory(client)
    before = readback(client, AUDIT)
    # Raw bodies also exercise non-finite values that httpx's json= encoder refuses.
    response = client.post(path, content=json.dumps(payload), headers={"Content-Type": "application/json"})
    assert inventory(client) == stock
    after = readback(client, AUDIT)
    if rejection:
        assert response.status_code == 422
        assert after == before
        return response.json()["detail"]

    assert response.status_code == 200
    assert len(after) == len(before) + 1
    previous_ids = {event["id"] for event in before}
    [event] = [event for event in after if event["id"] not in previous_ids]
    action = "prediction.shortage" if path == SHORTAGE else "optimization.recommendation_created"
    assert (event["action"], event["entity_type"], event["entity_id"]) == (action, "inventory", ITEM)
    assert event["timestamp"] and event["details"]
    return response.json()


def test_medical_kit_totals(client):
    rows = inventory(client)
    assert len(rows) == 3
    assert sum(row["quantity"] for row in rows) == 260
    assert sum(row["minimum_stock"] for row in rows) == 120
    balances = {row["warehouse_id"]: row["quantity"] - row["minimum_stock"] for row in rows}
    assert balances == {"WH-A": -30, "WH-B": 110, "WH-C": 60}
    assert sum(max(0, -value) for value in balances.values()) == 30
    assert sum(max(0, value) for value in balances.values()) == 170


def test_delivery_delay_and_transfer_handoff(client):
    normal = submit(client, SHORTAGE, estimate(lead_time_days=1))
    delayed = submit(client, SHORTAGE, estimate())
    for result, demand, target, shortage in [(normal, 10, 60, 40), (delayed, 30, 80, 60)]:
        assert result["item_name"] == ITEM
        assert result["estimated_demand_during_lead_time"] == demand
        assert result["recommended_replenishment"] == shortage
        assert result["shortage_predicted"] is True
        assert "deficit is 30" in result["explanation"]
        assert f"target is {target} " in result["explanation"]
    assert delayed["recommended_replenishment"] - normal["recommended_replenishment"] == 20

    target = 20 + delayed["recommended_replenishment"]
    assert target == 80
    request = proposal(destination_required=target, transport_capacity=45)
    first = submit(client, RECOMMEND, request)
    assert first["recommended_quantity"] == 45
    assert submit(client, RECOMMEND, request) == first
    submit(client, RECOMMEND, {**request, "minimum_reserve": 150}, rejection=True)


@pytest.mark.parametrize("changes, demand, target, shortage", [
    ({"current_stock": 100}, 30, 80, 0),
    ({"current_stock": 80}, 30, 80, 0),
    ({"current_stock": 65}, 30, 80, 15),
    ({"average_daily_use": 0}, 0, 50, 30),
    ({"lead_time_days": 0}, 0, 50, 30),
    ({"current_stock": 0, "minimum_stock": 0, "lead_time_days": 0}, 0, 0, 0),
    ({"current_stock": 50, "average_daily_use": 0.25}, 0.75, 50.75, 0.75),
    ({"current_stock": 10**400, "average_daily_use": 0.25}, 0.75, 50.75, 0),
])
def test_shortage_boundaries(client, changes, demand, target, shortage):
    request = estimate(**changes)
    result = submit(client, SHORTAGE, request)
    immediate_deficit = max(0, request["minimum_stock"] - request["current_stock"])
    assert result["estimated_demand_during_lead_time"] == demand
    assert result["recommended_replenishment"] == shortage
    assert result["shortage_predicted"] is (shortage > 0)
    assert f"target is {target} " in result["explanation"]
    assert f"deficit is {immediate_deficit}." in result["explanation"]


@pytest.mark.parametrize("stock, rate, demand", [
    (50, 0.001, 0.003), (50, 1e-28, 3e-28), (10**28 + 1, 1, 3),
])
def test_usage_at_reserve_does_not_hide_a_small_shortage(stock, rate, demand):
    result = shortage_prediction(current_stock=stock, average_daily_use=rate, lead_time_days=3, minimum_stock=stock)
    assert result["estimated_demand_during_lead_time"] == demand
    assert result["recommended_replenishment"] == demand
    assert result["shortage_predicted"] is True


def test_recommendation_is_the_largest_feasible_whole_transfer():
    for stock, reserve, destination, target, capacity in product(range(4), range(4), range(4), (1, 3), (1, 4)):
        request = TransferRequest(**proposal(
            source_quantity=stock, minimum_reserve=reserve, destination_quantity=destination,
            destination_required=target, transport_capacity=capacity,
        ))
        # Check each possible load independently of the service's minimum calculation.
        loads = [q for q in range(1, capacity + 1) if stock - q >= reserve and destination + q <= target]
        if loads:
            plan = transfer_recommendation(request)
            assert plan["recommended_quantity"] == max(loads)
            assert plan["source_remaining"] + plan["destination_after_transfer"] == stock + destination
        else:
            with pytest.raises(ValueError, match="No feasible transfer"):
                transfer_recommendation(request)


@pytest.mark.parametrize("changes, quantity, source_after, destination_after, remaining, limit", [
    ({"transport_capacity": 45}, 45, 105, 65, 15, "vehicle capacity"),
    ({"transport_capacity": 60}, 60, 90, 80, 0, "destination gap and vehicle capacity"),
    ({"transport_capacity": 200}, 60, 90, 80, 0, "destination gap"),
    ({"minimum_reserve": 130}, 20, 130, 40, 40, "source surplus"),
    ({"source_warehouse": "WH-C", "source_quantity": 90, "minimum_reserve": 30},
     60, 30, 80, 0, "all three constraints"),
    ({"destination_quantity": 0, "minimum_reserve": 0}, 60, 90, 60, 20, "vehicle capacity"),
])
def test_transfer_projections(client, changes, quantity, source_after, destination_after, remaining, limit):
    request = proposal(**changes)
    result = submit(client, RECOMMEND, request)
    assert result["item_name"] == ITEM
    assert result["source_warehouse"] == request["source_warehouse"]
    assert result["destination_warehouse"] == "WH-A"
    assert result["requires_human_approval"] is True
    assert result["recommended_quantity"] == quantity
    assert result["source_remaining"] == source_after
    assert result["destination_after_transfer"] == destination_after
    assert request["destination_required"] - result["destination_after_transfer"] == remaining
    assert f"limited to {quantity} by {limit}." in result["reason"]
    assert f"remaining shortage would be {remaining}." in result["reason"]


def test_defaults_and_trimmed_identifiers(client):
    result = submit(client, SHORTAGE, estimate(item_name=" Medical Kit ", current_stock="20"))
    assert result["recommended_replenishment"] == 60
    request = proposal(item_name=" Medical Kit ", source_warehouse=" WH-B", destination_warehouse="WH-A ")
    del request["minimum_reserve"], request["transport_capacity"]
    plan = submit(client, RECOMMEND, request)
    assert (plan["item_name"], plan["source_warehouse"], plan["destination_warehouse"]) == (ITEM, "WH-B", "WH-A")
    assert plan["recommended_quantity"] == 60


@pytest.mark.parametrize("changes", [
    {"minimum_reserve": 150}, {"minimum_reserve": 151}, {"source_quantity": 0},
    {"destination_quantity": 80}, {"destination_quantity": 100},
])
def test_no_feasible_transfer(client, changes):
    detail = submit(client, RECOMMEND, proposal(**changes), rejection=True)
    assert "No feasible transfer" in detail


@pytest.mark.parametrize("value", ["", "  \t\n"])
@pytest.mark.parametrize("path, payload, field", [
    (SHORTAGE, estimate, "item_name"),
    (RECOMMEND, proposal, "item_name"),
    (RECOMMEND, proposal, "source_warehouse"),
    (RECOMMEND, proposal, "destination_warehouse"),
])
def test_blank_identifiers(client, path, payload, field, value):
    detail = submit(client, path, payload(**{field: value}), rejection=True)
    assert detail[0]["loc"] == ["body", field]


@pytest.mark.parametrize("source, destination", [("WH-A", "WH-A"), (" WH-A ", "WH-A\t")])
def test_same_warehouse(client, source, destination):
    request = proposal(source_warehouse=source, destination_warehouse=destination)
    detail = submit(client, RECOMMEND, request, rejection=True)
    assert "different" in detail[0]["msg"]


@pytest.mark.parametrize("field, value", [
    ("current_stock", -1), ("minimum_stock", -1), ("average_daily_use", -0.1), ("lead_time_days", -1),
    ("current_stock", 1.5), ("lead_time_days", 1.5), ("minimum_stock", None),
    ("average_daily_use", "bad"), ("average_daily_use", False), ("lead_time_days", True),
    ("average_daily_use", "NaN"), ("average_daily_use", "Infinity"), ("average_daily_use", "-Infinity"),
    ("average_daily_use", float("inf")), ("current_stock", float("nan")), ("minimum_stock", float("-inf")),
    ("current_stock", [float("inf")]), ("lead_time_days", "three"), ("average_daily_use", ""),
])
def test_invalid_shortage_inputs(client, field, value):
    detail = submit(client, SHORTAGE, estimate(**{field: value}), rejection=True)
    assert detail[0]["loc"] == ["body", field]


def test_finite_rate_that_overflows_demand(client):
    detail = submit(client, SHORTAGE, estimate(average_daily_use=1e308), rejection=True)
    assert "too large" in detail


@pytest.mark.parametrize("field, value", [
    ("source_quantity", -1), ("destination_quantity", -1), ("destination_required", -1),
    ("minimum_reserve", -1), ("transport_capacity", 0), ("transport_capacity", -1),
    ("destination_required", 0), ("source_quantity", 1.5), ("minimum_reserve", "bad"),
    ("destination_quantity", None), ("transport_capacity", 0.5), ("destination_required", "NaN"),
    ("transport_capacity", True), ("minimum_reserve", False), ("source_quantity", float("inf")),
    ("destination_quantity", float("-inf")), ("transport_capacity", float("nan")),
    ("transport_capacity", {"amount": float("nan")}), ("destination_required", ""), ("source_quantity", "Infinity"),
])
def test_invalid_transfer_inputs(client, field, value):
    detail = submit(client, RECOMMEND, proposal(**{field: value}), rejection=True)
    assert detail[0]["loc"] == ["body", field]
