from fastapi import APIRouter, HTTPException
from app.models.schemas import TransferRequest
from app.repositories.store import add_audit
from app.services.logic import transfer_recommendation

router = APIRouter(prefix="/optimization", tags=["Resource Optimization"])

@router.post("/recommend")
def recommend_transfer(payload: TransferRequest):
    try:
        result = transfer_recommendation(payload)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    add_audit("optimization.recommendation_created", "inventory", payload.item_name, str(result))
    return result
