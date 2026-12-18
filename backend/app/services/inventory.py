from datetime import date, datetime
from decimal import Decimal
from typing import Iterable
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")


def usable_quantity(quantity_on_hand: Decimal, reserved_quantity: Decimal, minimum_reserve: Decimal,
                    batch_quantities: Iterable[tuple[date | None, Decimal]] | None = None) -> Decimal:
    """Units available after reservations, reserve and expired batch exclusions."""
    available = max(Decimal(0), quantity_on_hand - reserved_quantity)
    if batch_quantities is not None:
        today = datetime.now(INDIA).date()
        eligible = sum((qty for expiry, qty in batch_quantities if expiry is None or expiry >= today), Decimal(0))
        available = min(available, eligible)
    return max(Decimal(0), available - minimum_reserve)


def fefo_plan(batches, requested: Decimal, on_date: date | None = None):
    """Return (batch, quantity) allocations; expiring stock is consumed first."""
    today = on_date or datetime.now(INDIA).date()
    eligible = [batch for batch in batches if batch["expiry_date"] is None or batch["expiry_date"] >= today]
    eligible.sort(key=lambda batch: (batch["expiry_date"] is None, batch["expiry_date"] or date.max, batch.get("received_at") or date.min))
    remaining = requested
    allocations = []
    for batch in eligible:
        quantity = min(Decimal(batch["quantity"]), remaining)
        if quantity > 0:
            allocations.append((batch, quantity))
            remaining -= quantity
        if remaining <= 0:
            break
    if remaining > 0:
        raise ValueError("Requested quantity exceeds eligible unexpired batch stock.")
    return allocations
