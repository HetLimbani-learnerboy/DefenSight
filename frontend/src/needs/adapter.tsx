import { useState } from "react";
import { Panel } from "../components/ui";
import type { InventoryItem } from "../types";

// Swap these two exports for the team components when they land.
type FormProps = {
  rows: Pick<InventoryItem, "id" | "warehouse_id" | "item_name">[];
  onChange: () => void;
  onEstimate: (rowId: string, dailyUse: number, days: number) => void;
  result: {target: number; shortage: number} | null;
};

export function NeedsForm({rows, onChange, onEstimate, result}: FormProps) {
  return <>
    <form onChange={onChange} onSubmit={event => {
      event.preventDefault();
      const fields = new FormData(event.currentTarget);
      onEstimate(String(fields.get("row")), Number(fields.get("usage")), Number(fields.get("days")));
    }}>
      <label>Warehouse and item<select name="row" required>
        {rows.map(row => <option key={row.id} value={row.id}>{row.warehouse_id} · {row.item_name}</option>)}
      </select></label>
      <label>Daily use<input name="usage" type="number" min="0" step="any" defaultValue="10" required/></label>
      <label>Delivery time (days)<input name="days" type="number" min="0" defaultValue="3" required/></label>
      <button className="action primary">Estimate shortage</button>
    </form>
    {result && <p role="status">Target {result.target} · {result.shortage ? "Shortage " + result.shortage : "No replenishment recommended"}</p>}
  </>;
}

type TransferProps = {
  demo: boolean; incidentId: string; inventory: InventoryItem[];
  destinationId: string; target: number; onViewActivity: () => void;
};

export function Optimization({inventory, destinationId, target, onViewActivity, demo}: TransferProps) {
  const [offer, setOffer] = useState<number | null>(null);
  const to = inventory.find(item => item.id === destinationId)!;
  const from = inventory.find(item => item.item_name === to.item_name && item.warehouse_id !== to.warehouse_id);
  return <Panel title="Simulated transfer">
    <small>{demo ? "Sample stock" : "API balances"} · Local preview only. No transfer or activity entry is saved. Human approval required.</small>
    {from ? <>
      <p>Recorded stock · {from.warehouse_id} {from.quantity} → {to.warehouse_id} {to.quantity} · {to.item_name}</p>
      <form onChange={() => setOffer(null)} onSubmit={event => {
        event.preventDefault();
        const fields = new FormData(event.currentTarget);
        setOffer(Math.min(from.quantity - Number(fields.get("reserve")), target - to.quantity, Number(fields.get("capacity"))));
      }}>
        <label>Source reserve<input type="number" name="reserve" defaultValue={from.minimum_stock} min="0" required/></label>
        <label>Transport capacity<input type="number" name="capacity" defaultValue="45" min="0" required/></label>
        <button className="action">Preview transfer</button>
      </form>
      {offer !== null && <p role="status">{offer <= 0 ? "No feasible transfer" : <>
        <strong>Remaining gap {target - to.quantity - offer}</strong> · Offer {offer}<br/>
        Projected balances · {from.warehouse_id} {from.quantity - offer} · {to.warehouse_id} {to.quantity + offer}
      </>}</p>}
    </> : <p>No matching stock at another warehouse.</p>}
    <button className="text-button" onClick={onViewActivity}>View recent activity</button>
  </Panel>;
}
