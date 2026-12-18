import { localIdentity } from "../localIdentity";
import { useLayoutEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import type { InventoryItem } from "../types";

type OptimizationProps = {
  demo: boolean;
  incidentId: string;
  inventory: InventoryItem[];
  destinationId: string;
  target: number;
  onViewActivity: () => void;
};

type TransferRequest = {
  item_name: string;
  source_warehouse: string;
  destination_warehouse: string;
  source_quantity: number;
  destination_quantity: number;
  destination_required: number;
  minimum_reserve: number;
  transport_capacity: number;
};

type Recommendation = {
  item_name: string;
  source_warehouse: string;
  destination_warehouse: string;
  recommended_quantity: number;
  source_remaining: number;
  destination_after_transfer: number;
  reason: string;
  requires_human_approval: boolean;
};

const fixtures: InventoryItem[] = [
  { id: "fixture-wh-a-medical-kit", warehouse_id: "WH-A", item_name: "Medical Kit", quantity: 20, minimum_stock: 50 },
  { id: "fixture-wh-b-medical-kit", warehouse_id: "WH-B", item_name: "Medical Kit", quantity: 150, minimum_stock: 40 },
];

async function requestRecommendation(payload: TransferRequest): Promise<Recommendation> {
  const base = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
  const response = await fetch(`${base}/api/optimization/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...localIdentity("/api/optimization/recommend") },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    if (response.status === 422) throw new Error("No feasible transfer under the supplied stock, reserve and capacity constraints.");
    throw new Error("Recommendation unavailable. Check the connection and retry.");
  }
  return response.json() as Promise<Recommendation>;
}

function mockedRecommendation(payload: TransferRequest): Recommendation {
  const transferable = Math.max(0, payload.source_quantity - payload.minimum_reserve);
  const gap = Math.max(0, payload.destination_required - payload.destination_quantity);
  const quantity = Math.min(transferable, gap, payload.transport_capacity);
  if (quantity <= 0) throw new Error("No feasible transfer under the supplied stock, reserve and capacity constraints.");
  return {
    item_name: payload.item_name,
    source_warehouse: payload.source_warehouse,
    destination_warehouse: payload.destination_warehouse,
    recommended_quantity: quantity,
    source_remaining: payload.source_quantity - quantity,
    destination_after_transfer: payload.destination_quantity + quantity,
    reason: "Recommendation respects source reserve, destination demand gap and transport capacity.",
    requires_human_approval: true,
  };
}

export default function Optimization({ demo, incidentId, inventory, destinationId, target, onViewActivity, initialCapacity = 45 }: OptimizationProps & { initialCapacity?: number }) {
  const rows = demo && inventory.length === 0 ? fixtures : inventory;
  const destination = rows.find(row => row.id === destinationId);
  const sources = useMemo(() => destination
    ? rows.filter(row => row.id !== destination.id && row.item_name.trim().toLowerCase() === destination.item_name.trim().toLowerCase() && row.quantity > 0)
    : [], [destination, rows]);
  const [sourceId, setSourceId] = useState("");
  const [capacity, setCapacity] = useState(String(initialCapacity));
  const [proposal, setProposal] = useState<Recommendation | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const source = sources.find(row => row.id === sourceId) ?? sources[0];
  const parsedCapacity = Number(capacity);

  const revision = useRef(0);
  useLayoutEffect(() => {
    revision.current++;
    setLoading(false);
    setProposal(null);
    setError("");
  }, [demo, incidentId, destinationId, destination?.warehouse_id, destination?.item_name,
    destination?.quantity, target, source?.id, source?.warehouse_id, source?.quantity,
    source?.minimum_stock, capacity]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const request = ++revision.current;
    setProposal(null);
    setError("");
    setLoading(false);
    if (!destination || !source || !Number.isInteger(parsedCapacity) || parsedCapacity <= 0 || !Number.isInteger(target) || target <= 0) {
      setError("Choose a valid destination and source, and enter a positive whole number for capacity and target.");
      return;
    }
    const payload: TransferRequest = {
      item_name: destination.item_name,
      source_warehouse: source.warehouse_id,
      destination_warehouse: destination.warehouse_id,
      source_quantity: source.quantity,
      destination_quantity: destination.quantity,
      destination_required: target,
      minimum_reserve: source.minimum_stock,
      transport_capacity: parsedCapacity,
    };
    setLoading(true);
    try {
      const result = demo ? mockedRecommendation(payload) : await requestRecommendation(payload);
      if (request === revision.current) setProposal(result);
    } catch (reason) {
      if (request !== revision.current) return;
      setError(reason instanceof Error ? reason.message : "Recommendation unavailable. Check the connection and retry.");
    } finally {
      if (request === revision.current) setLoading(false);
    }
  }

  return <section className="optimization" aria-labelledby="optimization-title">
    <style>{styles}</style>
    <header className="opt-heading">
      <div><p className="opt-eyebrow">RESOURCE OPTIMIZATION{incidentId ? ` · INCIDENT ${incidentId}` : ""}</p>
        <h1 id="optimization-title">Propose a supply transfer</h1>
        <p>Review available stock and model a transfer. Stock balances are never changed here.</p></div>
      <span className="opt-badge">{demo ? "SIMULATED" : "LIVE DATA"}</span>
    </header>

    {!destination ? <div className="opt-empty" role="status">Destination inventory row is unavailable. Return to inventory and select a recorded row.</div> : <>
      <div className="opt-summary"><div><span>Receiving warehouse</span><strong>{destination.warehouse_id}</strong></div>
        <div><span>Item</span><strong>{destination.item_name}</strong></div>
        <div><span>Destination stock</span><strong>{destination.quantity}</strong></div>
        <div><span>Target quantity</span><strong>{target}</strong></div></div>
      {!sources.length ? <div className="opt-empty" role="status">No other warehouse has this item available to offer.</div> : <form onSubmit={submit}>
        <div className="opt-controls">
          <label>Source warehouse<select value={sourceId || sources[0].id} onChange={event => setSourceId(event.target.value)}>
            {sources.map(row => <option key={row.id} value={row.id}>{row.warehouse_id} · {row.item_name}</option>)}
          </select></label>
          <label>Transport capacity<input aria-label="Transport capacity" type="number" min="1" step="1" required value={capacity} onChange={event => setCapacity(event.target.value)} /></label>
        </div>
        <div className="opt-source"><span>Source stock <b>{source?.quantity ?? 0}</b></span><span>Reserve to keep <b>{source?.minimum_stock ?? 0}</b></span>
          <span>Transferable <b>{Math.max(0, (source?.quantity ?? 0) - (source?.minimum_stock ?? 0))}</b></span></div>
        <button className="opt-submit" type="submit" disabled={loading || !Number.isInteger(parsedCapacity) || parsedCapacity <= 0}>
          {loading ? "Calculating recommendation…" : proposal ? "Recalculate recommendation" : "Get recommendation"}
        </button>
      </form>}
      {error && <div className="opt-error" role="alert"><span>{error}</span><button type="button" onClick={event => { event.preventDefault(); const form = event.currentTarget.closest("section")?.querySelector("form"); form?.requestSubmit(); }}>Retry</button></div>}
      {proposal && <div className="opt-result" aria-live="polite">
        <div className="opt-result-title"><div><span className="opt-eyebrow">{demo ? "SIMULATED PROJECTION" : "PROPOSED TRANSFER"}</span><h2>{proposal.recommended_quantity} units suggested</h2></div><span className="opt-badge">Approval required</span></div>
        <div className="opt-projections"><div><span>{proposal.source_warehouse} projected balance</span><strong>{proposal.source_remaining}</strong></div>
          <div><span>{proposal.destination_warehouse} projected balance</span><strong>{proposal.destination_after_transfer}</strong></div>
          <div><span>Remaining gap to target</span><strong>{Math.max(0, target - proposal.destination_after_transfer)}</strong></div></div>
        <p className="opt-reason"><b>Limiting constraint</b> {parsedCapacity <= Math.max(0, (source?.quantity ?? 0) - (source?.minimum_stock ?? 0)) && parsedCapacity <= Math.max(0, target - destination.quantity)
          ? `Transport capacity (${parsedCapacity})` : source && source.quantity - source.minimum_stock <= target - destination.quantity
            ? `Source reserve (${source.minimum_stock} units kept)` : "Destination target gap"}. {proposal.reason}</p>
        <p className="opt-approval">A person must review and approve this recommendation. No stock has moved.</p>
        <button className="opt-link" type="button" onClick={onViewActivity}>View activity</button>
      </div>}
    </>}
  </section>;
}

/** Isolated fixture preview. Pass fixture-wh-a-medical-kit as destinationId to exercise it. */
export function OptimizationPreview() {
  const [capacity, setCapacity] = useState(45);
  const [reserve, setReserve] = useState(40);
  const previewRows = fixtures.map(row => row.id === "fixture-wh-b-medical-kit" ? { ...row, minimum_stock: reserve } : row);
  return <div className="opt-preview"><div className="opt-preview-controls"><b>Preview controls</b>
    <label>Capacity <select value={capacity} onChange={event => setCapacity(Number(event.target.value))}><option value={45}>45</option><option value={60}>60</option></select></label>
    <label>WH-B reserve <select value={reserve} onChange={event => setReserve(Number(event.target.value))}><option value={40}>40</option><option value={150}>150</option></select></label></div>
    <Optimization key={`${capacity}-${reserve}`} demo incidentId="fixture-incident" inventory={previewRows} destinationId="fixture-wh-a-medical-kit" target={80} onViewActivity={() => { }} initialCapacity={capacity} />
    <style>{styles}</style>
  </div>;
}

const styles = `
.optimization{--opt-ink:#172c3a;--opt-muted:#647887;--opt-line:#dce6e9;--opt-teal:#087e83;box-sizing:border-box;color:var(--opt-ink);font:inherit;width:100%;max-width:960px;margin:0 auto;padding:24px;background:#f5f8f8;border:1px solid var(--opt-line);border-radius:18px}.optimization *,.opt-preview *{box-sizing:border-box}.opt-heading{display:flex;justify-content:space-between;gap:20px;align-items:flex-start;margin-bottom:22px}.opt-heading h1{font-size:clamp(1.45rem,3vw,2rem);margin:5px 0 7px}.opt-heading p{color:var(--opt-muted);margin:0;line-height:1.5}.opt-eyebrow{font-size:.7rem;letter-spacing:.11em;font-weight:800;color:var(--opt-teal);margin:0}.opt-badge{white-space:nowrap;padding:7px 10px;border-radius:999px;background:#e3f3f1;color:#08746f;font-size:.7rem;font-weight:800}.opt-summary,.opt-projections{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.opt-summary>div,.opt-projections>div{background:white;border:1px solid var(--opt-line);border-radius:12px;padding:13px;min-width:0}.opt-summary span,.opt-projections span{display:block;color:var(--opt-muted);font-size:.76rem;margin-bottom:7px}.opt-summary strong,.opt-projections strong{font-size:1.2rem;overflow-wrap:anywhere}.opt-controls{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:22px 0 12px}.opt-controls label,.opt-preview-controls label{display:grid;gap:7px;font-size:.84rem;font-weight:700}.opt-controls input,.opt-controls select,.opt-preview-controls select{border:1px solid #b9c9ce;background:white;border-radius:9px;padding:11px;color:inherit;font:inherit;min-width:0}.opt-source{display:flex;gap:12px 24px;flex-wrap:wrap;color:var(--opt-muted);font-size:.84rem;padding:12px 0 18px}.opt-source b{color:var(--opt-ink);margin-left:4px}.opt-submit{border:0;border-radius:9px;background:#087e83;color:white;padding:12px 17px;font:inherit;font-weight:750;cursor:pointer}.opt-submit:disabled{opacity:.6;cursor:wait}.opt-empty,.opt-error{margin-top:16px;padding:14px;border:1px solid #f1d2a3;background:#fff9ed;border-radius:10px;line-height:1.5}.opt-error{display:flex;justify-content:space-between;align-items:center;gap:12px;color:#803c18}.opt-error button,.opt-link{background:none;border:0;color:#087e83;text-decoration:underline;font:inherit;font-weight:700;cursor:pointer}.opt-result{background:white;border:1px solid var(--opt-line);border-radius:14px;padding:18px;margin-top:20px}.opt-result-title{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:15px}.opt-result h2{margin:5px 0 0;font-size:1.35rem}.opt-projections{grid-template-columns:repeat(3,minmax(0,1fr))}.opt-projections strong{font-size:1.5rem}.opt-reason,.opt-approval{font-size:.87rem;line-height:1.5;color:var(--opt-muted)}.opt-approval{color:var(--opt-ink);font-weight:700}.opt-link{padding:5px 0}.opt-preview{max-width:1000px;margin:0 auto;padding:16px;background:#e9eeee}.opt-preview-controls{display:flex;align-items:end;gap:14px;flex-wrap:wrap;margin:0 auto 14px;max-width:960px}.opt-preview-controls b{margin-right:auto}.opt-preview-controls label{display:flex;align-items:center;gap:7px}.opt-preview-controls select{padding:6px}
@media(max-width:620px){.optimization{padding:17px;border-radius:12px}.opt-heading{display:block}.opt-badge{display:inline-flex;margin-top:12px}.opt-summary{grid-template-columns:repeat(2,minmax(0,1fr))}.opt-controls{grid-template-columns:1fr}.opt-projections{grid-template-columns:1fr}.opt-result-title{align-items:flex-start;flex-direction:column}.opt-source{gap:7px 16px}.opt-preview-controls{align-items:flex-start}.opt-preview-controls b{width:100%}}
`;
