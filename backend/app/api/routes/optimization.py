from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from app.core.security import require_roles
from app.models.schemas import TransferRequest
from app.repositories.store import add_audit
from app.core.config import settings

router = APIRouter(prefix="/optimization", tags=["Resource Optimization"])

@router.post("/recommend")
def recommend_transfer(payload: TransferRequest, _user=Depends(require_roles("ADMINISTRATOR", "LOGISTICS_OFFICER"))):
    source_quantity = payload.source_quantity
    destination_quantity = payload.destination_quantity
    minimum_reserve = payload.minimum_reserve
    if settings.storage_mode == "postgres":
        from app.db.models import InventoryBalance, InventoryItem, Warehouse, AuditEvent
        from app.db.session import get_session_factory
        from app.repositories.store import _inventory_json

        with get_session_factory().begin() as db:
            item = db.scalar(select(InventoryItem).where(
                func.lower(InventoryItem.name) == payload.item_name.strip().lower(),
                InventoryItem.is_active.is_(True),
            ))
            source_warehouse = db.scalar(select(Warehouse).where(
                func.lower(Warehouse.code) == payload.source_warehouse.strip().lower(),
                Warehouse.is_active.is_(True),
            ))
            destination_warehouse = db.scalar(select(Warehouse).where(
                func.lower(Warehouse.code) == payload.destination_warehouse.strip().lower(),
                Warehouse.is_active.is_(True),
            ))
            if not item or not source_warehouse or not destination_warehouse:
                raise HTTPException(422, "Choose an existing active item and source and destination warehouses.")
            if source_warehouse.id == destination_warehouse.id:
                raise HTTPException(422, "Source and destination warehouses must differ.")
            options = (selectinload(InventoryBalance.batches), selectinload(InventoryBalance.warehouse),
                       selectinload(InventoryBalance.item))
            source_balance = db.scalar(select(InventoryBalance).options(*options).where(
                InventoryBalance.warehouse_id == source_warehouse.id, InventoryBalance.item_id == item.id))
            destination_balance = db.scalar(select(InventoryBalance).options(*options).where(
                InventoryBalance.warehouse_id == destination_warehouse.id, InventoryBalance.item_id == item.id))
            if source_balance is None or destination_balance is None:
                raise HTTPException(422, "Both warehouses must have a recorded balance for this item.")
            source_record = _inventory_json(source_balance)
            destination_record = _inventory_json(destination_balance)
            source_quantity = source_record["quantity"]
            destination_quantity = destination_record["quantity"]
            minimum_reserve = int(source_balance.minimum_reserve)
            transferable = max(0, source_quantity - minimum_reserve)
            gap = max(0, payload.destination_required - destination_quantity)
            quantity = min(transferable, gap, payload.transport_capacity)
            if quantity <= 0:
                raise HTTPException(422, "No feasible transfer under current stock, reserve and capacity constraints.")
            result = {
                "item_name": item.name,
                "source_warehouse": source_warehouse.code,
                "destination_warehouse": destination_warehouse.code,
                "recommended_quantity": quantity,
                "source_remaining": source_quantity - quantity,
                "destination_after_transfer": destination_quantity + quantity,
                "limiting_constraint": _limiting_constraint(transferable, gap, payload.transport_capacity),
                "reason": "Recommendation uses recorded stock and respects source reserve, destination target and transport capacity.",
                "requires_human_approval": True,
            }
            db.add(AuditEvent(
                actor_id=_user.id if _user else None,
                action="optimization.recommendation_created",
                entity_type="inventory",
                entity_id=str(item.id),
                warehouse_id=destination_warehouse.id,
                after_data={**result, "projection_only": True},
            ))
        return result

    transferable = max(0, source_quantity - minimum_reserve)
    gap = max(0, payload.destination_required - destination_quantity)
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
        "limiting_constraint": _limiting_constraint(transferable, gap, payload.transport_capacity),
        "reason": "Recommendation respects source reserve, destination demand gap and transport capacity.",
        "requires_human_approval": True
    }
    add_audit("optimization.recommendation_created", "inventory", payload.item_name, str(result), _user.id if _user else None)
    return result


def _limiting_constraint(transferable: int, gap: int, capacity: int) -> str:
    minimum = min(transferable, gap, capacity)
    limits = []
    if transferable == minimum:
        limits.append("source_reserve")
    if gap == minimum:
        limits.append("destination_target")
    if capacity == minimum:
        limits.append("transport_capacity")
    return ", ".join(limits)
