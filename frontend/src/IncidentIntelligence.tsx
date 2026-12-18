import { Component, lazy, Suspense, useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { MapPin, Plus, X } from "lucide-react";
import { Action, PageHeading, Panel, Row } from "./components/ui";
import type { AssessmentEvent, Incident, IncidentInput } from "./types";
import type { Workspace } from "./useWorkspace";
import "./incidents.css";

const IncidentMap = lazy(() => import("./components/IncidentMap"));
const empty: Incident[] = [];
const status = (value: AssessmentEvent["assessment_status"]) =>
  ({ unassessed:"Unassessed", under_review:"Under review", verified:"Verified" })[value];

class MapBoundary extends Component<{ children: ReactNode }> {
  state = { failed: false };
  static getDerivedStateFromError() { return {failed:true}; }
  render() {
    return this.state.failed ? <p role="alert">3D view unavailable. Select an incident from the list or enter coordinates manually.</p> : this.props.children;
  }
}

type Editor = { mode:"register"; latitude?:number; longitude?:number } |
  { mode:"assess"; incident:Incident };

function IncidentDialog({ editor, workspace, close, saved }: {
  editor: Editor; workspace: Workspace; close: () => void; saved: (item: Incident) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [revision, setRevision] = useState(editor.mode === "assess" ? editor.incident.revision ?? 0 : 0);
  const current = editor.mode === "assess" ? workspace.data.incidents?.find(x => x.id === editor.incident.id) : undefined;
  const changed = current && (current.revision ?? 0) !== revision;
  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => element.close();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving || changed) return;
    const form = new FormData(event.currentTarget);
    const read = (key:string) => String(form.get(key) ?? "").trim();
    if (editor.mode === "register" && (read("title").length < 3 || !read("category"))) {
      setError("Enter a title of at least three characters and a category.");
      return;
    }
    if (editor.mode === "assess" && !read("note")) {
      setError("Describe your findings before saving.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const item = editor.mode === "register" ? await workspace.register({
        title:read("title"), category:read("category"), description:read("description"),
        latitude:Number(read("latitude")), longitude:Number(read("longitude")),
        severity:read("severity") as IncidentInput["severity"], assessment_status:"unassessed"
      }) : await workspace.assess(editor.incident, {
        assessment_status:read("status") === "verified" ? "verified" : "under_review",
        note:read("note"), revision
      });
      saved(item);
    } catch (cause) {
      setSaving(false);
      setError(cause instanceof Error ? cause.message : "Unable to save. Check your connection.");
    }
  }

  return <dialog className="incident-dialog" ref={dialog} aria-labelledby="dialog-title"
    onCancel={event => { event.preventDefault(); if (!saving) close(); }}>
    <form onSubmit={submit}>
      <div className="incident-actions">
        <h2 id="dialog-title">{editor.mode === "register" ? "Register incident" : "Record assessment"}</h2>
        <button type="button" className="text-button" disabled={saving} aria-label="Close" onClick={close}><X size={18}/></button>
      </div>
      <small>{workspace.demo ? "Sample only · Changes clear on reload" : workspace.data.summary?.data_mode ?? "Incident API"}</small>
      {editor.mode === "register" ? <>
        <label>Incident title<input name="title" required minLength={3} maxLength={120} placeholder="Cold wave at North shelter"/></label>
        <div className="field-pair">
          <label>Category<input required name="category" defaultValue="Infrastructure" maxLength={80}/></label>
          <label>Severity<select name="severity" defaultValue="medium">
            {["low","medium","high","critical"].map(value => <option key={value} value={value}>{value}</option>)}
          </select></label>
        </div>
        <div className="field-pair">
          <label>Latitude<input name="latitude" type="number" step="any" min="-90" max="90" required defaultValue={editor.latitude?.toFixed(5)}/></label>
          <label>Longitude<input name="longitude" type="number" step="any" min="-180" max="180" required defaultValue={editor.longitude?.toFixed(5)}/></label>
        </div>
        <small>Decimal degrees. Confirm the location before submitting.</small>
        <label>Description<textarea name="description" rows={3} maxLength={2000} placeholder="What happened and who is affected?"/></label>
      </> : <>
        <h3>{editor.incident.title}</h3>
        <label>Assessment status<select name="status" defaultValue="under_review">
          <option value="under_review">{editor.incident.assessment_status === "verified" ? "Reopen review" : "Under review"}</option>
          <option value="verified">Verified</option>
        </select></label>
        <label>Findings<textarea name="note" rows={5} required maxLength={1000} placeholder="Describe the inspection and evidence for this status."/></label>
        <small>Manual review only. Verification does not approve a transfer.</small>
        {changed && <div className="notice">A newer assessment exists. {status(current.assessment_status)} · {current.history?.[current.history.length - 1]?.note}
          <button type="button" className="action" onClick={() => {setRevision(current.revision ?? 0);setError("");}}>Acknowledge update</button>
        </div>}
      </>}
      {error && <p role="alert" className="notice">{error} <button type="button" className="text-button" onClick={workspace.refresh}>Refresh data</button></p>}
      <div className="incident-actions">
        <button type="button" className="action" disabled={saving} onClick={close}>Cancel</button>
        <button className="action primary" disabled={saving || workspace.loading || changed}>
          {saving ? "Saving…" : editor.mode === "register" ? "Save incident" : "Save assessment"}
        </button>
      </div>
    </form>
  </dialog>;
}

function Timeline({ history }: { history: AssessmentEvent[] }) {
  const last = history.length - 1;
  const [index, setIndex] = useState(last);
  const [playing, setPlaying] = useState(false);
  useEffect(() => {
    if (!playing || index >= last) return;
    const timer = window.setTimeout(() => {
      setIndex(index + 1);
      if (index + 1 === last) setPlaying(false);
    }, 2200);
    return () => window.clearTimeout(timer);
  }, [playing, index, last]);
  if (!history.length) return <p>No timestamped events are available for this older record.</p>;
  const selected = history[index];
  const select = (value:number) => { setPlaying(false); setIndex(value); };
  return <>
    {last > 0 && <div className="playback">
      <button className="action" onClick={() => {
        if (index === last) setIndex(0);
        setPlaying(!playing);
      }}>{playing ? "Pause" : "Replay"}</button>
      <input aria-label="History position" type="range" min="0" max={last} value={index} onChange={e => select(+e.target.value)}/>
      <span>{index + 1} / {history.length}</span>
    </div>}
    <div aria-live="polite" className="event-detail">
      <small>{index === last ? "Latest record" : "Historical record"} · {new Date(selected.timestamp).toLocaleString()}</small>
      <b>{status(selected.assessment_status)}</b>
      <p>{selected.note}</p>
    </div>
    <ol className="event-list">{history.map((event, i) =>
      <li key={i}><button aria-current={i === index ? "step" : undefined} onClick={() => select(i)}>
        <time dateTime={event.timestamp}>{new Date(event.timestamp).toLocaleString()}</time>
        {event.kind === "registration" ? "Registered" : status(event.assessment_status)}
      </button></li>)}</ol>
  </>;
}

export default function IncidentIntelligence({ workspace, review }: { workspace: Workspace; review: string | null }) {
  const {data, loading, demo, refresh} = workspace;
  const incidents = data.incidents ?? empty;
  const selected = incidents.find(row => row.id === review) ?? incidents[0];
  const [editor, setEditor] = useState<Editor | null>(null);
  const [message, setMessage] = useState("");
  const history = selected?.history ?? [];
  function select(id:string) {
    setMessage("");
    location.hash = "incidents?review=" + encodeURIComponent(id);
  }
  return <div className="incident-page">
    <PageHeading title="Incident intelligence" subtitle={demo ? "Sample workspace · Changes clear on reload" : "Manual reporting and assessment history"}>
      <button className="action primary" disabled={loading} onClick={() => setEditor({mode:"register"})}><Plus size={17}/>Register incident</button>
    </PageHeading>
    <label className="incident-picker">Incident register · {incidents.length}
      <select disabled={!selected} value={selected?.id ?? ""} onChange={event => select(event.target.value)}>
        {!selected && <option value="">{loading ? "Loading…" : "No incidents"}</option>}
        {incidents.map(item => <option key={item.id} value={item.id}>{item.title} · {item.id.slice(0,8)}</option>)}
      </select>
    </label>
    <div role="status" className="cyan">{message}</div>
    {review && review !== selected?.id && !loading && <p className="notice">The linked record is unavailable in this workspace.</p>}
    <div className="columns">
      <section className="panel incident-area" aria-label="Incident area">
        <div className="map-frame">
          <MapBoundary><Suspense fallback={<p>Loading 3D map…</p>}>
            <IncidentMap incidents={incidents} reviewId={selected?.id} sample={demo} onRefresh={refresh}
              onSelect={select} onLocate={(latitude,longitude) => setEditor({mode:"register",latitude,longitude})}/>
          </Suspense></MapBoundary>
        </div>
        <small>Use coordinates registers at the map center. Expand the map for layers and filters.</small>
      </section>
      <Panel title="Assessment details">
        {selected ? <>
          <div className={"caption " + (selected.severity === "critical" ? "red" : "amber")}>{selected.severity} severity · {selected.id.slice(0,8)}</div>
          <h3>{selected.title}</h3><p>{selected.description || "No description supplied."}</p>
          <Row label={selected.category} detail="Reported location">
            <span><MapPin size={14}/> {selected.latitude.toFixed(4)}, {selected.longitude.toFixed(4)}</span>
          </Row>
          <Row label="Assessment" detail="Manual report">
            <b className={selected.assessment_status === "verified" ? "green" : "amber"}>{status(selected.assessment_status)}</b>
          </Row>
          {history[history.length - 1]?.kind === "assessment" && <p>{history[history.length - 1]?.note}</p>}
          <div className="incident-actions">
            <button className="action" disabled={loading} onClick={() => setEditor({mode:"assess",incident:selected})}>Record assessment</button>
            <Action href={"#inventory?review=" + encodeURIComponent(selected.id)}>Check supplies</Action>
            <Action primary href={"#predictions?review=" + encodeURIComponent(selected.id)}>Estimate needs</Action>
          </div>
        </> : <p>{loading ? "Loading incidents…" : "Register an incident to start an assessment."}</p>}
      </Panel>
    </div>
    {selected && <Panel title="Incident timeline"><Timeline key={selected.id + ":" + history.length} history={history}/></Panel>}
    {editor && <IncidentDialog editor={editor} workspace={workspace} close={() => setEditor(null)}
      saved={item => {
        setEditor(null);
        select(item.id);
        setMessage(editor.mode === "register" ? "Incident registered." : "Assessment recorded.");
      }}/>}
  </div>;
}
