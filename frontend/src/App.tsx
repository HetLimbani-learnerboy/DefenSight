import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Globe } from "lucide-react";
import { Activity, FileText, LayoutDashboard, Map, Package, RefreshCw, ShieldCheck, Workflow } from "lucide-react";
import { useWorkspace } from "./useWorkspace";
import Dashboard, { ActivityList } from "./Dashboard";
import { Action, PageHeading, Panel } from "./components/ui";
import Inventory from "./inventory";
import Predictions from "./needs";

import IncidentIntelligence from "./IncidentIntelligence";
const Simulation = lazy(() => import("./simulation"));
const modules = [
  ["dashboard", "Dashboard", "Dashboard", LayoutDashboard],
  ["simulation", "3D supply simulation", "3D simulation", Globe],
  ["incidents", "Incident intelligence", "Incidents", Map],
  ["inventory", "Equipment & inventory", "Inventory", Package],
  ["predictions", "Predictions", "Predictions", Activity],
  ["optimization", "Resource optimization", "Transfers", Workflow],
  ["reports", "Reports & audit", "Reports", FileText],
] as const;

function currentRoute() {
  const [path, query] = location.hash.slice(1).split("?");
  const [page, label] = modules.find(([id]) => id === path) ?? modules[0];
  return { page, label, review: new URLSearchParams(query).get("review") };
}

function Sidebar({ page }: { page: string }) {
  return <aside className="sidebar">
    <a className="brand" href="#dashboard"><ShieldCheck size={32} aria-hidden/>DefenSight</a>
    <nav aria-label="Workspace">
      <div className="caption">Workspace</div>
      {modules.map(([id, label, , Icon]) =>
        <a key={id} href={"#" + id} aria-current={page === id ? "page" : undefined}>
          <Icon size={19} aria-hidden/>{label}
        </a>)}
    </nav>
    <select aria-label="Module" value={page} onChange={event => location.hash = event.target.value}>
      {modules.map(([id, , short]) => <option key={id} value={id}>{short}</option>)}
    </select>
    <div className="rail-note"><b>Winter relief</b><small>Demonstration environment</small></div>
  </aside>;
}

export default function App() {
  const [{ page, label, review }, setPage] = useState(currentRoute);
  const main = useRef<HTMLElement>(null);
  const workspace = useWorkspace();
  const { data, demo, loading, updated, offline, failed, refresh, toggleSample } = workspace;
  useEffect(() => {
    function navigate() {
      const route = currentRoute();
      setPage(route);
      if (route.page === "reports" && !demo) refresh();
      window.scrollTo(0, 0);
      main.current?.focus({preventScroll:true});
    }
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, [demo]);
  useEffect(() => { document.title = label + " | DefenSight"; }, [label]);

  if (page === "simulation") return <Suspense fallback={<p role="status">Loading supply globe…</p>}><Simulation/></Suspense>;
  return <div className="shell">
    <Sidebar page={page}/>
    <main ref={main} tabIndex={-1} className="workspace">
        <header className="workspace-bar">
          <span>Winter relief &nbsp; / &nbsp; <b>{label}</b></span>
          <div className="tools">
            <span className="caption cyan">{demo ? "Sample data" : data.summary?.data_mode ?? "API"}</span>
            {!offline && <button className="text-button" onClick={toggleSample}>{demo ? "Use API" : "Try sample"}</button>}
            <button className="action" onClick={refresh} disabled={loading}>
              <RefreshCw size={15} aria-hidden/>{loading ? "Loading…" : "Refresh"}
            </button>
          </div>
        </header>
        <div role="status">
          {offline ? <p className="notice">API unavailable. Showing the fictional winter relief scenario. Refresh to reconnect.</p>
            : !demo && failed.length > 0 && <p className="notice">Could not refresh {failed.join(", ")}. Previous values may be stale.</p>}
        </div>
        {page === "dashboard" ? <Dashboard workspace={workspace}/> :
          page === "incidents" ? <IncidentIntelligence workspace={workspace} review={review}/> :
          page === "inventory" ? <Inventory key={String(demo) + review} workspace={workspace} review={review}/> :
          page === "predictions" ? <Predictions workspace={workspace} review={review}/> : <>
          <PageHeading title={label}><Action href="#dashboard">Dashboard</Action></PageHeading>
          {page === "reports" ? <Panel title="Recent workspace activity">{loading && !demo ? <p>Loading activity…</p> : <ActivityList events={data.audit}/>}</Panel>
            : <Panel title="Transfer preview"><p>Estimate a shortage first to compare projected balances.</p><Action href="#predictions">Open Predictions</Action></Panel>}
        </>}
        <footer className="workspace-footer">{demo ? "Fictional incident and inventory data" :
          updated ? "Last complete refresh · " + updated : "Demonstration environment"}</footer>
    </main>
  </div>;
}
