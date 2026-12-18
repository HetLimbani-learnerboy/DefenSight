import { useRef, useState } from "react";
import { api } from "../api";
import { Action, PageHeading, Panel } from "../components/ui";
import type { Workspace } from "../useWorkspace";
import type { InventoryItem } from "../types";
import { NeedsForm, Optimization } from "./adapter";
import "./needs.css";

export default function Predictions({workspace, review}: {workspace: Workspace; review: string | null}) {
  const {data, demo, loading, failed, refresh} = workspace;
  const incidents = data.incidents ?? [];
  const inventory = data.inventory ?? [];
  const selected = incidents.find(item => item.id === review);
  const unavailable = !demo && failed.some(key => key === "incidents" || key === "inventory");
  return <div className="needs">
    <PageHeading title="Predictions" subtitle={demo ? "Simulated estimates · Sample records" : "Estimates are recorded in workspace activity"}>
      <Action href={selected ? "#incidents?review=" + encodeURIComponent(selected.id) : "#incidents"}>Incident register</Action>
    </PageHeading>
    {!demo && loading ? <p role="status">Loading incidents and inventory…</p> :
      unavailable ? <p role="alert">Could not load current records. <button className="action" onClick={refresh}>Retry</button></p> :
      !incidents.length ? <p>Register an incident to estimate needs.</p> : <>
        <Panel title="Relief incident">
          <select aria-label="Saved incident" value={selected?.id ?? ""} onChange={event => {
            location.hash = "predictions?review=" + encodeURIComponent(event.target.value);
          }}>
            <option disabled value="">Choose a saved incident</option>
            {incidents.map(item => <option key={item.id} value={item.id}>{item.title} · {item.id.slice(0,8)}</option>)}
          </select>
          {review && !selected && <p role="alert">Incident unavailable. Choose another record.</p>}
        </Panel>
        {!inventory.length ? <p>No inventory records. Refresh after stock is added.</p> :
          selected && <Estimate key={String(demo) + selected.id} incidentId={selected.id} inventory={inventory} demo={demo}/>}
      </>}
  </div>;
}

type EstimateProps = { incidentId: string; inventory: InventoryItem[]; demo: boolean };

function Estimate({incidentId, inventory, demo}: EstimateProps) {
  const version = useRef(0);
  const pending = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<{
    destinationId: string; target: number; shortage: number; demand: number;
  } | null>(null);

  function clear() {
    version.current++;
    pending.current = false;
    setBusy(false);
    setError("");
    setResult(null);
  }

  async function estimate(rowId: string, dailyUse: number, days: number) {
    if (pending.current) return;
    clear();
    const row = inventory.find(item => item.id === rowId);
    const demand = dailyUse * days;
    if (!row || !Number.isFinite(dailyUse) || dailyUse < 0 || !Number.isSafeInteger(days) ||
        days < 0 || !Number.isFinite(demand) || demand > Number.MAX_SAFE_INTEGER - row.minimum_stock) {
      setError("Choose a stock record and check the usage and delivery time.");
      return;
    }
    const request = version.current;
    pending.current = true;
    setBusy(true);
    try {
      const required = row.minimum_stock + demand;
      const shortage = demo ? Math.max(0, required - row.quantity) :
        (await api.shortage({
          item_name: row.item_name, current_stock: row.quantity, minimum_stock: row.minimum_stock,
          average_daily_use: dailyUse, lead_time_days: days
        })).recommended_replenishment;
      if (!Number.isFinite(shortage) || shortage < 0) throw new Error();
      if (request === version.current) setResult({
        destinationId: row.id, demand, shortage, target: shortage ? row.quantity + shortage : required
      });
    } catch {
      if (request === version.current) setError("Estimate unavailable. Submit again to retry.");
    } finally {
      if (request === version.current) {
        pending.current = false;
        setBusy(false);
      }
    }
  }

  return <>
    <Panel title="Demand before delivery">
      <NeedsForm rows={inventory} onChange={clear} onEstimate={estimate} result={result}/>
      <div role="status">{busy ? "Estimating…" : result && "Expected demand · " + Number(result.demand.toFixed(2))}</div>
      {error && <p role="alert">{error}</p>}
    </Panel>
    {result && result.shortage > 0 && (Number.isSafeInteger(result.target) && Number.isInteger(result.shortage)
      ? <Optimization demo={demo} incidentId={incidentId} inventory={inventory}
          destinationId={result.destinationId} target={result.target} onViewActivity={() => { location.hash = "reports"; }}/>
      : <p role="status">Transfer proposals require a whole-unit target. Review daily use and delivery delay.</p>)}
  </>;
}
