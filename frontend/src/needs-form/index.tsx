import { useState } from "react";
import "./form.css";

type Props = {
  rows: { id: string; warehouse_id: string; item_name: string }[];
  onChange: () => void;
  onEstimate: (rowId: string, dailyUse: number, days: number) => void;
  result: { target: number; shortage: number } | null;
};

function formatDays(days: number) {
  return days === 1 ? "1 day" : days + " days";
}

export default function NeedsForm({ rows, onChange, onEstimate, result }: Props) {
  const [rowId, setRowId] = useState("");
  const [error, setError] = useState("");
  const [base, setBase] = useState("3");
  const [fog, setFog] = useState(false);
  const [submitted, setSubmitted] = useState<{ row: string; days: number } | null>(null);
  const [previous, setPrevious] = useState<number | null>(null);
  const baseDays = base === "" ? NaN : Number(base);
  const days = baseDays + (fog ? 2 : 0);
  const validDelay = Number.isSafeInteger(baseDays) && baseDays >= 0 && Number.isSafeInteger(days);
  const selected = rows.find(row => row.id === rowId) ?? rows[0];
  if (!selected) return <p role="status">No inventory available. Add stock to estimate a shortage.</p>;

  const warehouses = [...new Set(rows.map(row => row.warehouse_id))];
  const items = rows.filter(row => row.warehouse_id === selected.warehouse_id);

  function edited() {
    setPrevious(submitted?.row === selected.id ? submitted.days : null);
    setError("");
    onChange();
  }

  function changeWarehouse(warehouse: string) {
    const options = rows.filter(row => row.warehouse_id === warehouse);
    const match = options.find(row => row.item_name === selected.item_name);
    setRowId((match ?? options[0]).id);
    edited();
  }

  return <div className="needs-form">
    <form onSubmit={event => {
      event.preventDefault();
      const fields = event.currentTarget.elements;
      const dailyUse = (fields.namedItem("usage") as HTMLInputElement).valueAsNumber;
      if (!validDelay || !Number.isFinite(dailyUse) || dailyUse < 0 ||
          dailyUse * days > Number.MAX_SAFE_INTEGER) {
        setError("Enter a smaller daily use or delivery delay to calculate demand accurately.");
        return;
      }
      setPrevious(submitted?.row === selected.id ? submitted.days : null);
      setSubmitted({ row: selected.id, days });
      onEstimate(selected.id, dailyUse, days);
    }}>
      <label>Warehouse
        <select name="row" value={selected.warehouse_id} onChange={event => changeWarehouse(event.target.value)}>
          {warehouses.map(id => <option key={id}>{id}</option>)}
        </select>
      </label>
      <label>Item
        <select name="item" value={selected.id} onChange={event => {
          setRowId(event.target.value);
          edited();
        }}>
          {items.map(row => <option key={row.id} value={row.id}>{row.item_name}</option>)}
        </select>
      </label>
      <label>Daily use
        <input name="usage" type="number" required min="0" step="any" defaultValue="10" onInput={edited}/>
      </label>
      <label>Base delivery delay (days)
        <input name="days" type="number" required min="0" max={Number.MAX_SAFE_INTEGER - (fog ? 2 : 0)} step="1" value={base}
          onChange={event => {
            setBase(event.currentTarget.value);
            edited();
          }}/>
      </label>
      <div className="needs-form-scenario">
        <label>
          <input type="checkbox" checked={fog} onChange={event => {
            setFog(event.currentTarget.checked);
            edited();
          }}/>
          Fog adds 2 days (fictional)
        </label>
        <div role="status" aria-atomic="true">
          Effective delay <strong>{validDelay ? formatDays(days) : "Enter valid days"}</strong>
          {previous !== null && submitted?.row === selected.id &&
            <div>Previous submitted delay {formatDays(previous)}</div>}
        </div>
      </div>
      <button type="submit">Estimate shortage</button>
    </form>
    {error && <p role="alert">{error}</p>}
    <div role="status">
      {!error && result && <div className="needs-form-result">
        Target <b>{result.target}</b> ·{" "}
        {result.shortage === 0
          ? <span className="needs-form-covered">No replenishment recommended · Stock covered</span>
          : <span className="needs-form-short">Shortage <b>{result.shortage}</b></span>}
      </div>}
    </div>
  </div>;
}
