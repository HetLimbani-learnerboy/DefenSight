import { Action, PageHeading, Panel, Row } from "./components/ui";
import StatCard from "./components/StatCard";
import type { Incident } from "./types";
import type { Workspace } from "./useWorkspace";
import shelter from "./shelter.svg";
import { balances, inventoryDate } from "./inventory/stock";

const ranks = {critical: 4, high: 3, medium: 2, low: 1};

export function ActivityList({ events, latest = false }: {
  events?: Record<string, unknown>[]; latest?: boolean;
}) {
  if (!events) return <p>Activity unavailable</p>;
  if (!events.length) return <p>No activity recorded yet.</p>;
  const sorted = [...events].sort((a,b) => String(b.timestamp).localeCompare(String(a.timestamp)));
  return <>{sorted.slice(0, latest ? 1 : undefined).map(event =>
    <Row key={String(event.id ?? event.timestamp)}
      label={String(event.action).replace(/[._]/g," ")}
      detail={String(event.entity_id) + " · " + new Date(String(event.timestamp)).toLocaleString()}>
      {latest && <Action href="#reports">View log</Action>}
    </Row>)}</>;
}

const reviewLink = (incident: Incident) => "#incidents?review=" + encodeURIComponent(incident.id);

function IncidentArea({ incident, demo }: { incident: Incident; demo: boolean }) {
  return <a className="area" href={reviewLink(incident)} aria-label={"Open incident map for " + incident.title}>
    {demo ? <img src={shelter} alt="North shelter between the West and East depots"/> :
      <div className="coordinate-grid">
        <span className="locator" aria-hidden/>
        <b>{incident.latitude.toFixed(4)}°, {incident.longitude.toFixed(4)}°</b>
        <span>{incident.title}</span>
      </div>}
    <span className="legend">{demo ? "Schematic · ● Incident   ■ Depot" : "Coordinates · Open 3D map →"}</span>
  </a>;
}

export default function Dashboard({ workspace }: { workspace: Workspace }) {
  const { data: { incidents, inventory, summary, audit }, demo, loading } = workspace;
  const open = incidents?.filter(item => item.assessment_status !== "verified")
    .sort((a,b) => ranks[b.severity] - ranks[a.severity]);
  const priority = open?.[0];
  const kits = inventory && balances(inventory, "medical kit", inventoryDate());
  const total = kits?.reduce((sum, item) => sum + item.usable, 0);
  const warehouses = kits?.length;
  const below = kits?.filter(item => item.usable < item.minimum);
  // Only the winter fixture has a known demand rate and delivery time.
  const gap = kits?.reduce((sum, item) => {
    const demand = demo && item.warehouse === "WH-A" ? 3 * 10 : 0;
    return sum + Math.max(0, item.minimum + demand - item.usable);
  }, 0);
  const unknown = loading ? "Loading…" : "Unavailable";
  const review = priority ? <Action primary href={reviewLink(priority)}>Review incident</Action> :
    <Action primary href="#incidents">Open map</Action>;

  return <>
    <PageHeading title="Winter relief overview"
      subtitle={demo ? "North district  /  18 December 2026" : "Incident and logistics overview"}>
      {review}
    </PageHeading>
    <div className="stats" aria-busy={loading}>
      <StatCard label="Active incidents" value={open?.length ?? unknown}
        hint={priority ? "Awaiting verification" : "Open assessments"} tone={open?.length ? "amber" : ""}/>
      <StatCard label="Medical kits" value={total ?? unknown}
        hint={kits ? "Across " + warehouses + (warehouses === 1 ? " warehouse" : " warehouses") : "Total on hand"}/>
      <StatCard label={demo ? "Projected gap" : "Stock deficit"}
        value={gap === undefined ? unknown : gap + " kits"} tone={gap ? "amber" : ""}
        hint={demo ? "3 days to delivery" : "Below warehouse minimums"}/>
      <StatCard label="Equipment checks" value={summary?.maintenance_required ?? unknown}
        hint="Maintenance required" tone="cyan"/>
    </div>
    <div className="columns">
      <Panel title="Incident area">
        {priority ? <IncidentArea incident={priority} demo={demo && priority.id === "INC-018"}/> :
          <p>{incidents ? "No incidents awaiting assessment." : unknown}</p>}
      </Panel>
      <Panel title="Priority review">
        {priority ? <>
          <div className={"caption " + (priority.severity === "critical" ? "red" : "amber")}>
            {priority.severity} severity · {priority.id.slice(0, 8)}
          </div>
          <h3>{priority.title}</h3>
          <p>{priority.description || priority.category}</p>
        </> : <p>{incidents ? "No pending reviews." : unknown}</p>}
        {demo && priority?.id === "INC-018" ? <>
          <Row label="WH-A · Medical kits" detail="20 available · 50 minimum"><b className="amber">Low stock</b></Row>
          <Row label="Transfer" detail="Awaiting review">No plan</Row>
        </> : <Row label="Medical kit inventory" detail="Across all warehouses">
          {below ? below.length + " below minimum" : unknown}
        </Row>}
        <Action href={priority ? "#inventory?review=" + encodeURIComponent(priority.id) : "#inventory"}>Check inventory</Action>
      </Panel>
    </div>
    <Panel title="Latest activity">
      {loading && !audit ? <p>Loading…</p> : <ActivityList events={audit} latest/>}
    </Panel>
  </>;
}
