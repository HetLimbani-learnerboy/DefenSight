from collections.abc import Collection


INITIAL_APPLICATION_TABLES = frozenset({
    "users",
    "roles",
    "user_roles",
    "incidents",
    "incident_assessments",
    "incident_events",
    "warehouses",
    "equipment",
    "maintenance_records",
    "inventory_items",
    "inventory_balances",
    "inventory_batches",
    "stock_movements",
    "consumption_records",
    "shortage_calculations",
    "demand_forecasts",
    "maintenance_predictions",
    "transfer_requests",
    "transfer_lines",
    "transfer_events",
    "transfer_receipts",
    "audit_events",
    "attachments",
    "report_records",
})


def include_autogenerate_object(
    name: str,
    object_type: str,
    application_tables: Collection[str],
) -> bool:
    return object_type != "table" or name in application_tables
