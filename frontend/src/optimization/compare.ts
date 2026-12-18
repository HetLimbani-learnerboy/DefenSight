import { balances, inventoryDate, itemKey } from "../inventory/stock.ts";
import type { InventoryItem } from "../types";

export function compare(rows: InventoryItem[], destination: InventoryItem, target: number,
  capacity: number, reserves: Record<string, string>, today = inventoryDate()) {
  const same = rows.filter(row => itemKey(row.item_name) === itemKey(destination.item_name));
  const stocks = new Map(balances(same, destination.item_name, today).map(b => [b.warehouse, b]));
  const counts = new Map<string, number>();
  for (const row of same) counts.set(row.warehouse_id, (counts.get(row.warehouse_id) ?? 0) + 1);
  const usable = stocks.get(destination.warehouse_id)!.usable;
  const need = target - usable;
  const blocked = counts.get(destination.warehouse_id)! > 1 ? "Correct duplicate destination rows before comparing."
    : !Number.isSafeInteger(target) || target < 0 ? "Check the target."
    : need <= 0 ? "Usable stock covers the target." : "";
  const options = same.filter(row => row.warehouse_id !== destination.warehouse_id).map(row => {
    const stock = stocks.get(row.warehouse_id)!;
    const input = reserves[row.id] ?? String(row.minimum_stock);
    const reserve = Number(input);
    const spare = stock.usable - reserve;
    const reason = counts.get(row.warehouse_id)! > 1 ? "Duplicate rows · correct inventory"
      : stock.excluded ? "Expired or invalid expiry"
      : !input || !Number.isSafeInteger(reserve) || reserve < row.minimum_stock ? "Enter a whole reserve at or above minimum"
      : spare <= 0 ? "No surplus above reserve"
      : !Number.isSafeInteger(capacity) || capacity <= 0 ? "Enter a positive whole capacity" : blocked;
    const offer = reason ? 0 : Math.min(spare, need, capacity);
    const limits = [offer === capacity && "Transport capacity", offer === spare && "Source reserve",
      offer === need && "Destination target gap"].filter(Boolean).join(" + ");
    return {row, reserve, input, reason, offer, limits, available: stock.usable};
  }).sort((a,b) => b.offer - a.offer || (a.row.warehouse_id < b.row.warehouse_id ? -1 :
    a.row.warehouse_id > b.row.warehouse_id ? 1 : 0));
  return {usable, blocked, options};
}
