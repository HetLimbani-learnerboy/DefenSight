import { useEffect, useState } from "react";
import { api } from "./api";
import type { AssessmentInput, Incident, IncidentInput, InventoryItem } from "./types";

type Resources = { [K in "incidents" | "inventory" | "summary" | "audit" | "equipment"]:
  Awaited<ReturnType<typeof api[K]>> };
type Snapshot = Partial<Resources>;

const sampleIncident: Incident = {
  history: [
    {kind:"registration", timestamp:"2026-12-18T08:00:00+05:30", assessment_status:"unassessed", note:"Incident registered"},
    {kind:"assessment", timestamp:"2026-12-18T08:30:00+05:30", assessment_status:"under_review", note:"Shelter access reported disrupted. Confirm the revised delivery time."}
  ],
  revision: 1,
  id: "INC-018", title: "Cold wave at North shelter", category: "Winter relief",
  severity: "high", assessment_status: "under_review", latitude: 30.32, longitude: 78.03,
  description: "Deliveries to the shelter are delayed. Check whether supplies will last until resupply."
};
const kits = (warehouse_id: string, quantity: number, minimum_stock: number): InventoryItem =>
  ({ id: warehouse_id, warehouse_id, item_name: "Medical Kit", quantity, minimum_stock });

export const sample: Resources = {
  incidents: [sampleIncident],
  inventory: [kits("WH-A", 20, 50), kits("WH-B", 150, 40), kits("WH-C", 90, 30)],
  equipment: [
    {id:"EQ-014", name:"Portable generator", category:"Power", warehouse_id:"WH-A", condition:"maintenance", health_score:62},
    {id:"EQ-025", name:"Space heater", category:"Heating", warehouse_id:"WH-A", condition:"healthy", health_score:95}
  ],
  summary: {incident_count:1, open_incidents:1, equipment_count:2, maintenance_required:1,
    inventory_records:3, low_stock_records:1, data_mode:"Sample data"},
  audit: [{action:"Incident reported", entity_id:"INC-018", timestamp:"2026-12-18T08:00:00+05:30"}]
};

export function useWorkspace() {
  const [scenario, setScenario] = useState<Resources>(sample);
  const [revision, setRevision] = useState(0);
  const [data, setData] = useState<Snapshot>({});
  const [failed, setFailed] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [updated, setUpdated] = useState("");
  const [useSample, setUseSample] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setFailed([]);
    async function read(key: keyof Resources) {
      try {
        const value = await api[key]();
        if (active) setData(previous => ({...previous, [key]: value}));
        return true;
      } catch {
        if (active) setFailed(previous => [...previous, key]);
        return false;
      }
    }
    Promise.all((["incidents","summary","inventory","equipment","audit"] as const).map(read))
      .then(results => {
        if (!active) return;
        if (results.every(Boolean)) setUpdated(new Date().toLocaleTimeString());
        setLoading(false);
      });
    return () => { active = false; };
  }, [revision]);

  const offline = !loading && Object.keys(data).length === 0;
  const demo = useSample || offline;
  function publish(item: Incident, action: string) {
    const upsert = (rows: Incident[] = []) => [item, ...rows.filter(row => row.id !== item.id)];
    if (demo) {
      const event = {action, entity_id:item.id, timestamp:new Date().toISOString()};
      setScenario(previous => ({...previous, incidents:upsert(previous.incidents), audit:[...previous.audit, event]}));
    }
    else {
      setData(previous => ({...previous, incidents:upsert(previous.incidents)}));
      setRevision(value => value + 1);
    }
    return item;
  }
  async function register(input: IncidentInput) {
    const item: Incident = demo ? {
      ...input, id:crypto.randomUUID(),
      history:[{kind:"registration", timestamp:new Date().toISOString(),
        assessment_status:input.assessment_status, note:"Incident registered"}]
    } : await api.createIncident(input);
    return publish(item, "Incident registered");
  }
  async function assess(current: Incident, input: AssessmentInput) {
    const item: Incident = demo ? {
      ...current, revision:input.revision + 1, assessment_status:input.assessment_status,
      history:[...(current.history ?? []), {kind:"assessment", timestamp:new Date().toISOString(),
        assessment_status:input.assessment_status, note:input.note}]
    } : await api.assess(current.id, input);
    return publish(item, "Assessment " + input.assessment_status.replace("_"," "));
  }
  return { data: demo ? scenario : data, loading, updated, failed, demo, offline, register, assess,
    toggleSample: () => setUseSample(value => !value),
    refresh: () => setRevision(value => value + 1) };
}

export type Workspace = ReturnType<typeof useWorkspace>;
