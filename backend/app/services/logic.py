from decimal import Decimal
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

def shortage_prediction(current_stock: int, average_daily_use: float, lead_time_days: int, minimum_stock: int):
    expected = Decimal(str(average_daily_use)) * lead_time_days
    shortage = max(Decimal(0), expected + minimum_stock - current_stock)
    return {
        "estimated_demand_during_lead_time": expected.quantize(Decimal("0.01")),
        "recommended_replenishment": shortage,
        "shortage_predicted": shortage > 0,
        "explanation": "Simple baseline calculation. Replace with a model trained on historical consumption."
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
