from fastapi import APIRouter, HTTPException
from app.models.schemas import TransferRequest
from app.repositories.store import add_audit

router = APIRouter(prefix="/optimization", tags=["Resource Optimization"])

@router.post("/recommend")
def recommend_transfer(payload: TransferRequest):
    transferable = max(0, payload.source_quantity - payload.minimum_reserve)
    gap = max(0, payload.destination_required - payload.destination_quantity)
    quantity = min(transferable, gap, payload.transport_capacity)
    if quantity <= 0:
        raise HTTPException(422, "No feasible transfer under the supplied stock, reserve and capacity constraints.")
    result = {
        "item_name": payload.item_name,
        "source_warehouse": payload.source_warehouse,
        "destination_warehouse": payload.destination_warehouse,
        "recommended_quantity": quantity,
        "source_remaining": payload.source_quantity - quantity,
        "destination_after_transfer": payload.destination_quantity + quantity,
        "reason": "Recommendation respects source reserve, destination demand gap and transport capacity.",
        "requires_human_approval": True
    }
    add_audit("optimization.recommendation_created", "inventory", payload.item_name, str(result))
    return result
