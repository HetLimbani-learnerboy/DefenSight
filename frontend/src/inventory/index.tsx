import { useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { ArrowRight, ChevronRight, X } from "lucide-react";
import { api } from "../api";
import { PageHeading, Panel, Row } from "../components/ui";
import StatCard from "../components/StatCard";
import type { Equipment } from "../types";
import type { Workspace } from "../useWorkspace";
import { balances, inventoryDate, itemKey, stockMetrics } from "./stock";
import type { Balance } from "./stock";
import "./inventory.css";

const conditions = {
  healthy: ["Healthy", "green"], monitor: ["Monitor", "amber"],
  maintenance: ["Maintenance", "amber"], critical: ["Critical", "red"]
};
const sampleLabels: Record<string,string> = {
  "WH-A": "North shelter", "WH-B": "West depot", "WH-C": "East depot"
};

function Dialog({title, children, close}: {title:string; children:ReactNode; close:()=>void}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return <dialog ref={ref} className="stock-dialog" aria-labelledby="stock-dialog-title" onCancel={close}>
    <header><h2 id="stock-dialog-title">{title}</h2>
      <button className="text-button" aria-label="Close" onClick={close}><X size={20}/></button>
    </header>
    {children}
  </dialog>;
}

function Profile({asset, close}: {asset:Equipment; close:()=>void}) {
  const [label, tone] = conditions[asset.condition];
  return <Dialog title={asset.name} close={close}>
    <p>{asset.category} · {asset.warehouse_id}</p>
    <Row label="Condition" detail="Last reported"><b className={tone}>{label}</b></Row>
    <Row label="Health score" detail="Recorded value">{asset.health_score} / 100</Row>
    <Row label="Serial number">{asset.serial_number || "Not recorded"}</Row>
    <Row label="Equipment ID">{asset.id}</Row>
  </Dialog>;
}

function Estimate({stock, item, workspace, close}: {
  stock:Balance; item:string; workspace:Workspace; close:()=>void;
}) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{target:number; shortage:number}>();
  const [error, setError] = useState("");
  async function calculate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const use = Number(form.get("use"));
    const days = Number(form.get("days"));
    const target = stock.minimum + use * days;
    setBusy(true);
    setError("");
    try {
      const shortage = workspace.demo ? Math.max(0, target - stock.usable) :
        (await api.shortage({item_name:item, current_stock:stock.usable, minimum_stock:stock.minimum,
          average_daily_use:use, lead_time_days:days})).recommended_replenishment;
      setResult({target, shortage});
      if (!workspace.demo) workspace.refresh();
    } catch {
      setError("Estimate unavailable. Check the connection and retry.");
    } finally { setBusy(false); }
  }
  return <Dialog title="Estimate shortage" close={close}>
    <p>{stock.warehouse} · {item} · {stock.usable} usable</p>
    <form onSubmit={calculate} onChange={() => {setResult(undefined); setError("");}}>
      <fieldset disabled={busy}>
        <label>Units used per day<input name="use" type="number" required min="0" step="1" defaultValue={10}/></label>
        <label>Days until delivery<input name="days" type="number" required min="0" step="1" defaultValue={3}/></label>
      </fieldset>
      <small>Rule-based estimate. {workspace.demo ? "Calculated locally." : "Each calculation adds an audit entry."} Stock stays unchanged.</small>
      <button className="action primary" disabled={busy || workspace.loading || !!result}>
        {busy ? "Calculating…" : "Calculate"}
      </button>
    </form>
    {error && <p role="alert" className="notice">{error}</p>}
    <div role="status">{result && <Row label={result.shortage ? "Projected shortage" : "Demand covered"}
      detail={`Target ${result.target} including ${stock.minimum} reserve · ${stock.usable} available`}>
      <b className={result.shortage ? "amber" : "green"}>{result.shortage} units</b>
    </Row>}</div>
  </Dialog>;
}

export default function Inventory({workspace, review}: {workspace:Workspace; review:string|null}) {
  const {data:{inventory, equipment, incidents}, demo, loading, failed} = workspace;
  const [itemChoice, setItem] = useState("");
  const [warehouseChoice, setWarehouse] = useState("");
  const [search, setSearch] = useState("");
  const [profile, setProfile] = useState("");
  const [estimate, setEstimate] = useState(false);
  const incident = incidents?.find(row => row.id === review);
  const items = new Map((inventory ?? []).map(row => [itemKey(row.item_name), row.item_name.trim()]));
  const item = items.get(itemChoice) ?? items.get("medical kit") ?? [...items.values()][0] ?? "";
  const rows = balances(inventory ?? [], item, inventoryDate());
  const warehouses = [...new Set([...rows.map(row => row.warehouse), ...(equipment ?? []).map(asset => asset.warehouse_id)])].sort();
  const warehouse = warehouses.includes(warehouseChoice) ? warehouseChoice : rows[0]?.warehouse ?? warehouses[0] ?? "";
  const stock = rows.find(row => row.warehouse === warehouse);
  const metrics = stock && stockMetrics(rows, stock);
  const max = Math.max(1, ...rows.map(row => row.usable));
  const excluded = rows.reduce((total,row) => total + row.excluded,0);
  const assets = equipment?.filter(asset => asset.warehouse_id === warehouse);
  const matching = assets?.filter(asset => [asset.name, asset.id, asset.category, asset.serial_number, asset.condition]
    .join(" ").toLowerCase().includes(search.trim().toLowerCase()));
  const active = assets?.find(asset => asset.id === profile);
  const unavailable = loading ? "Loading…" : "Unavailable";
  const unit = itemKey(item) === "medical kit" ? "kits" : "units";
  const stale = !demo && failed.includes("inventory");
  function chooseWarehouse(value:string) {
    setWarehouse(value);
    setSearch("");
  }

  return <div className="stock-page">
    <PageHeading title="Equipment & inventory" subtitle={incident?.title ?? "Warehouse balances and equipment condition"}>
      <button className="action primary" disabled={!stock || loading || stale} onClick={() => setEstimate(true)}>
        Estimate shortage <ArrowRight size={16}/>
      </button>
    </PageHeading>
    {incident && <a className="cyan" href={"#incidents?review=" + encodeURIComponent(incident.id)}>← Back to incident</a>}
    <div className="stock-filters">
      <label>Warehouse<select value={warehouse} disabled={!warehouses.length} onChange={e => chooseWarehouse(e.target.value)}>
        {!warehouses.length && <option value="">No warehouses</option>}
        {warehouses.map(id => <option key={id} value={id}>{id}{demo && sampleLabels[id] ? " · " + sampleLabels[id] : ""}</option>)}
      </select></label>
      <label>Supply item<select value={itemKey(item)} disabled={!items.size}
        onChange={e => {setItem(e.target.value); setSearch("");}}>
        {!items.size && <option value="">No items</option>}
        {[...items].map(([id,name]) => <option key={id} value={id}>{name}</option>)}
      </select></label>
    </div>
    {stock && metrics ? <div className="stats">
      <StatCard label="On hand" value={stock.usable} hint={warehouse + " · usable " + unit}/>
      <StatCard label="Minimum" value={stock.minimum} hint="Safety stock"/>
      <StatCard label="Current deficit" value={metrics.deficit} tone={metrics.deficit ? "amber" : "green"}
        hint={metrics.deficit ? "Below minimum" : "Minimum covered"}/>
      <StatCard label="Spare stock" value={metrics.spare} tone="green"
        hint={metrics.donors.map(row => row.warehouse).join(" · ") || "No surplus elsewhere"}/>
    </div> : <p role="status">{!inventory ? unavailable : !inventory.length ? "No inventory records yet." :
      "No balance recorded for this item at " + warehouse + ". Select a stocked warehouse below."}</p>}
    <div className="columns">
      <Panel title={item ? item + " by warehouse" : "Warehouse comparison"}>
        {!inventory ? <p>{unavailable}</p> : !rows.length ? <p>Add inventory through the inventory API to compare stock.</p> :
          rows.map(row => <button className="balance" key={row.warehouse}
            aria-pressed={warehouse === row.warehouse} onClick={() => chooseWarehouse(row.warehouse)}>
            <span><b>{row.warehouse}{demo && sampleLabels[row.warehouse] ? " · " + sampleLabels[row.warehouse] : ""}</b>
              <span>{row.usable} {unit}</span></span>
            <span className="stock-track" aria-hidden><i className={row.usable < row.minimum ? "amber" : "cyan"}
              style={{width:100 * row.usable / max + "%"}}/></span>
            <small>Minimum {row.minimum} · {row.usable < row.minimum ? (row.minimum-row.usable) + " short" :
              row.usable === row.minimum ? "At minimum" : (row.usable-row.minimum) + " spare"}
              {row.nextExpiry && " · Next expiry " + row.nextExpiry}</small>
          </button>)}
        {!!excluded && <p className="notice">{excluded} {unit} excluded across warehouses due to expired or invalid dates.</p>}
      </Panel>
      <Panel title="Equipment checks">
        <label>Search equipment at {warehouse || "warehouse"}
          <input type="search" placeholder="Name, serial number or condition" value={search} onChange={e => setSearch(e.target.value)}/>
        </label>
        {!matching ? <p>{unavailable}</p> : !matching.length ? <p>{assets?.length ? "No matching equipment." : "No equipment recorded here."}</p> :
          matching.map(asset => <button className="asset" key={asset.id} onClick={() => setProfile(asset.id)}>
            <span><b>{asset.name}</b><small>{asset.serial_number || asset.id.slice(0,8)} · {asset.health_score}% health</small></span>
            <span className={conditions[asset.condition][1]}>{conditions[asset.condition][0]}</span>
            <ChevronRight size={16}/>
          </button>)}
        <small>Open an equipment profile for details. Equipment is counted separately from supplies.</small>
      </Panel>
    </div>
    {active && <Profile asset={active} close={() => setProfile("")}/>}
    {estimate && stock && !stale && <Estimate key={[warehouse,item,stock.usable,stock.minimum].join(":")}
      stock={stock} item={item} workspace={workspace} close={() => setEstimate(false)}/>}
  </div>;
}
