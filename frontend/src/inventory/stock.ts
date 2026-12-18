import type { InventoryItem } from "../types";

export type Balance = {
  warehouse: string;
  usable: number;
  minimum: number;
  excluded: number;
  nextExpiry?: string;
};

export function itemKey(name: string) {
  return name.trim().toLowerCase();
}

// Inventory dates are inclusive calendar dates in the India demo workspace.
export function inventoryDate(now = new Date()) {
  return new Intl.DateTimeFormat("sv-SE", {timeZone: "Asia/Kolkata"}).format(now);
}

export function balances(rows: InventoryItem[], item: string, today: string) {
  const groups = new Map<string, Balance>();
  for (const row of rows) {
    if (itemKey(row.item_name) !== itemKey(item)) continue;
    const warehouse = row.warehouse_id;
    const balance: Balance = groups.get(warehouse) ?? {warehouse, usable:0, minimum:0, excluded:0};
    // A reserve is per warehouse and item. Avoid counting it twice across batches.
    balance.minimum = Math.max(balance.minimum, row.minimum_stock);
    const expiry = row.expiry_date;
    const valid = expiry && /^\d{4}-\d{2}-\d{2}$/.test(expiry) &&
      Number.isFinite(Date.parse(expiry)) && new Date(expiry).toISOString().slice(0,10) === expiry;
    if (expiry && (!valid || expiry < today)) {
      balance.excluded += row.quantity;
    } else {
      balance.usable += row.quantity;
      if (expiry && (!balance.nextExpiry || expiry < balance.nextExpiry)) balance.nextExpiry = expiry;
    }
    groups.set(warehouse, balance);
  }
  return [...groups.values()].sort((a,b) => a.warehouse.localeCompare(b.warehouse));
}

export function stockMetrics(rows: Balance[], selected: Balance) {
  const deficit = Math.max(0, selected.minimum - selected.usable);
  const donors = rows.filter(row => row.warehouse !== selected.warehouse && row.usable > row.minimum);
  const spare = donors.reduce((sum, row) => sum + row.usable - row.minimum, 0);
  return { deficit, donors, spare };
}
