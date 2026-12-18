import { useEffect, useState } from "react";
import { Activity, Boxes, BrainCircuit, FileText, LayoutDashboard, Map, Package, RefreshCw, ShieldCheck, Workflow } from "lucide-react";
import { api } from "./api";
import type { Equipment, Incident, Summary } from "./types";
import StatCard from "./components/StatCard";
import IncidentMap from "./components/IncidentMap";

const emptySummary: Summary = { incident_count: 0, open_incidents: 0, equipment_count: 0, maintenance_required: 0, inventory_records: 0, low_stock_records: 0, data_mode: "Loading" };

export default function App() {
  const [summary, setSummary] = useState<Summary>(emptySummary);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [equipment, setEquipment] = useState<Equipment[]>([]);
  const [page, setPage] = useState("3D Incident Analysis");
  const [error, setError] = useState("");

  async function load() {
    try {
      setError("");
      const [s, i, e] = await Promise.all([api.summary(), api.incidents(), api.equipment()]);
      setSummary(s); setIncidents(i); setEquipment(e);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not connect to backend");
    }
  }
  useEffect(() => { void load(); }, []);

  const nav = [
    ["3D Incident Analysis", Map], ["Dashboard", LayoutDashboard],
    ["Equipment & Inventory", Package], ["AI Predictions", BrainCircuit],
    ["Resource Optimization", Workflow], ["Reports & Audit", FileText]
  ] as const;

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><ShieldCheck size={22}/></div><div><b>DefenSight</b><small>INCIDENT INTELLIGENCE</small></div></div>
      <div className="nav-caption">WORKSPACE</div>
      {nav.map(([label, Icon]) => <button key={label} className={`nav-item ${page === label ? "active" : ""}`} onClick={() => setPage(label)}><Icon size={17}/>{label}</button>)}
      <div className="sidebar-bottom"><span className="status-dot"/> Demo environment <small>Local / AWS-ready starter</small></div>
    </aside>
    <main className={`main${page === "3D Incident Analysis" ? " map-main" : ""}`}>
      {page === "3D Incident Analysis" ? (
        <IncidentMap
          incidents={incidents}
          apiError={error}
          onRefresh={() => void load()}
        />
      ) : (
        <>
          <header className="topbar"><div><span className="eyebrow">DEFENCE SUPPORT PLATFORM</span><h1>{page}</h1></div><button className="refresh" onClick={() => void load()}><RefreshCw size={16}/> Refresh</button></header>
          {error && <div className="alert">Backend connection error: {error}. Start the FastAPI server and check VITE_API_BASE_URL.</div>}
          {page === "Dashboard" ? <>
            <section className="welcome"><div><span className="eyebrow">OVERVIEW</span><h2>Incident & logistics overview</h2><p>Monitor incidents, equipment condition and inventory availability in one workspace.</p></div><span className="demo-pill">SAMPLE DATA / DEMO</span></section>
            <section className="stats-grid">
              <StatCard label="REGISTERED INCIDENTS" value={summary.incident_count} hint={`${summary.open_incidents} awaiting verification`}/>
              <StatCard label="EQUIPMENT RECORDS" value={summary.equipment_count} hint={`${summary.maintenance_required} need maintenance`}/>
              <StatCard label="INVENTORY RECORDS" value={summary.inventory_records} hint={`${summary.low_stock_records} low-stock records`}/>
              <StatCard label="OPEN ASSESSMENTS" value={summary.open_incidents} hint="Require authorized review"/>
            </section>
            <section className="panel"><div className="panel-heading"><div><h3>Equipment status</h3><p>Latest registered equipment</p></div><Activity size={18}/></div>
              {equipment.length === 0 ? <p className="muted">No equipment records yet. Add sample data through the API docs.</p> : equipment.slice(0, 6).map(item => <div className="list-row" key={item.id}><div><b>{item.name}</b><small>{item.warehouse_id} · {item.health_score}% health</small></div><span className={`status ${item.condition}`}>{item.condition}</span></div>)}
            </section>
            <section className="panel"><div className="panel-heading"><div><h3>Recent incidents</h3><p>Sample incident register</p></div><Boxes size={18}/></div>
              {incidents.length === 0 ? <p className="muted">No incidents yet. Use the API docs to create your first sample incident.</p> : <div className="table-wrap"><table><thead><tr><th>Incident</th><th>Category</th><th>Severity</th><th>Assessment</th></tr></thead><tbody>{incidents.map(x => <tr key={x.id}><td>{x.title}</td><td>{x.category}</td><td><span className={`status ${x.severity}`}>{x.severity}</span></td><td>{x.assessment_status}</td></tr>)}</tbody></table></div>}
            </section>
          </> : <section className="panel placeholder"><div className="placeholder-icon"><Package size={28}/></div><h2>{page}</h2><p>This section is scaffolded in the starter. Its backend API endpoints and data models are ready for extension. Follow README.md for the implementation order.</p><a href={`${import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"}/docs`} target="_blank" rel="noreferrer">Open interactive backend API documentation ↗</a></section>}
          <footer>DefenSight · Demonstration environment · AI recommendations require human verification</footer>
        </>
      )}
    </main>
  </div>;
}
