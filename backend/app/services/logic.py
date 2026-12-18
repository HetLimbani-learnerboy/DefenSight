from decimal import Decimal
from fractions import Fraction
from sys import float_info

from app.models.schemas import TransferRequest
from app.repositories.store import list_records

def maintenance_prediction(health_score: float, operating_hours: float):
    # Transparent demo heuristic only. Replace with a trained, validated model.
    risk = min(0.99, max(0.01, (100 - health_score) / 100 + operating_hours / 100000))
    level = "high" if risk >= 0.60 else "medium" if risk >= 0.30 else "low"
    return {
        "risk_score": round(risk, 3),
        "risk_level": level,
        "explanation": "Demo estimate based on supplied health score and operating hours; not a validated failure prediction."
    }

def _units(value: Fraction) -> int | float:
    return value.numerator if value.denominator == 1 else float(value)


def shortage_prediction(
    current_stock: int, average_daily_use: float | Decimal, lead_time_days: int, minimum_stock: int
) -> dict[str, int | float | bool | str]:
    # Keep the decimal rate exact until after subtracting stock, even for very small gaps.
    expected = Fraction(str(average_daily_use)) * lead_time_days
    target = minimum_stock + expected
    if target > float_info.max:
        raise ValueError("The usage and lead time produce a stock target too large to represent.")
    immediate_deficit = max(0, minimum_stock - current_stock)
    shortage = _units(max(Fraction(0), target - current_stock))
    return {
        "estimated_demand_during_lead_time": float(expected),
        "recommended_replenishment": shortage,
        "shortage_predicted": shortage > 0,
        "explanation": (
            f"Today's deficit is {immediate_deficit}. The target is {_units(target)} "
            f"({minimum_stock} reserve + {_units(expected)} expected use). "
            f"With {current_stock} available, the projected shortage is {shortage}."
        ),
    }


def transfer_recommendation(payload: TransferRequest) -> dict[str, str | int | bool]:
    surplus = max(0, payload.source_quantity - payload.minimum_reserve)
    # destination_required is the full target, including the stock already at the destination.
    gap = max(0, payload.destination_required - payload.destination_quantity)
    if not gap:
        raise ValueError("No feasible transfer. Destination stock already meets the target.")
    if not surplus:
        raise ValueError("No feasible transfer. Source stock is at or below its reserve.")

    limits = {
        "source surplus": surplus, "destination gap": gap, "vehicle capacity": payload.transport_capacity,
    }
    quantity = min(limits.values())
    binding = [name for name, limit in limits.items() if limit == quantity]
    codes = {"source surplus": "source_reserve", "destination gap": "destination_target", "vehicle capacity": "transport_capacity"}
    limiting_factors = "all three constraints" if len(binding) == 3 else " and ".join(binding)
    destination_after = payload.destination_quantity + quantity
    remaining = max(0, payload.destination_required - destination_after)
    return {
        "item_name": payload.item_name,
        "source_warehouse": payload.source_warehouse,
        "destination_warehouse": payload.destination_warehouse,
        "recommended_quantity": quantity,
        "source_remaining": payload.source_quantity - quantity,
        "destination_after_transfer": destination_after,
        "limiting_constraint": ", ".join(codes[name] for name in binding),
        "reason": (
            f"The source can spare {surplus} above reserve. The destination needs {gap} "
            f"to reach {payload.destination_required}. The vehicle holds {payload.transport_capacity}. "
            f"The proposal is limited to {quantity} by {limiting_factors}. "
            f"The remaining shortage would be {remaining}."
        ),
        "requires_human_approval": True,
    }


def dashboard_summary():
    incidents = list_records("incidents", limit=1000000)
    equipment = list_records("equipment", limit=1000000)
    inventory = list_records("inventory", limit=1000000)
    return {
        "incident_count": len(incidents),
        "open_incidents": sum(1 for x in incidents if x.get("assessment_status") != "verified"),
        "equipment_count": len(equipment),
        "maintenance_required": sum(1 for x in equipment if x.get("condition") in ("maintenance", "critical")),
        "inventory_records": len(inventory),
        "low_stock_records": sum(1 for x in inventory if int(x.get("quantity", 0)) <= int(x.get("minimum_stock", 0))),
        "data_mode": "PostgreSQL" if __import__("app.core.config", fromlist=["settings"]).settings.storage_mode == "postgres" else "Local in-memory demo"
    }
