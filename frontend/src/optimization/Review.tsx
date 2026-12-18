import { useEffect, useRef, useState } from "react";
import * as api from "./proposals";
import type { Proposal, Draft, Decision } from "./proposals";

type Props = {
  demo: boolean;
  incident: string;
  draft?: Draft;
  sourceAfter: number;
  destinationAfter: number;
};

export function Review({demo, incident, draft, sourceAfter, destinationAfter}: Props) {
  const [records, setRecords] = useState<Proposal[]>([]);
  const submitting = useRef(false);
  const [busy, setBusy] = useState(!demo);
  const [message, setMessage] = useState("");
  const [reload, setReload] = useState(0);
  const key = "optimization-demo:" + incident;
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const rows: Proposal[] = demo ? JSON.parse(sessionStorage.getItem(key) || "[]") : await api.list(incident);
        if (active) setRecords(rows.filter(row => row.incident_id === incident));
      } catch {
        if (active) setMessage("Could not load decisions. Retry with Reload proposals.");
      } finally {
        if (active) setBusy(false);
      }
    }
    void load();
    return () => { active = false; };
  }, [demo, incident, key, reload]);

  const saved = draft && records.some(row =>
    (Object.keys(draft) as (keyof Draft)[]).every(field => row[field] === draft[field]));
  async function update(decision?: {record: Proposal, status: Decision}) {
    if (busy || submitting.current) return;
    submitting.current = true;
    setBusy(true);
    setMessage("");
    try {
      let result: Proposal;
      if (decision) {
        const {record, status} = decision;
        result = demo ? {...record, status} : await api.review(record.id, status);
      } else if (draft && !saved) {
        const token = "optimization-retry:" + JSON.stringify(draft);
        const request_id = demo ? crypto.randomUUID() : sessionStorage.getItem(token) || crypto.randomUUID();
        if (!demo) sessionStorage.setItem(token, request_id);
        result = demo ? {...draft, request_id, id: request_id, created_at: new Date().toISOString(),
          status: "pending", offer: draft.expected_offer, target: draft.expected_target,
          source_after: sourceAfter, destination_after: destinationAfter,
          remaining_gap: draft.expected_target - destinationAfter} : await api.create(draft, request_id);
        if (!demo) sessionStorage.removeItem(token);
      } else return;
      if (result.incident_id !== incident) throw new Error("Incident changed. Reload proposals.");
      const next = [result, ...records.filter(row => row.id !== result.id)];
      if (demo) sessionStorage.setItem(key, JSON.stringify(next));
      setRecords(next);
    } catch (error) {
      setMessage((error instanceof Error ? error.message : "Connection interrupted.") +
        (decision ? " Reload proposals to verify the decision." : " Retry Save proposal with the same inputs."));
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }

  return <section className="opt-result" aria-label="Incident proposals">
    <h2>{demo ? "Simulated proposals · this tab" : "Incident proposals"}</h2>
    <p>Demonstration review only. Decisions do not dispatch supplies or change inventory.</p>
    {draft && <button className="opt-submit" disabled={busy || saved} onClick={() => update()}>
      {saved ? "Proposal saved" : "Save proposal"}</button>}
    <button className="opt-link" disabled={busy} onClick={() => {
      setBusy(true); setMessage(""); setReload(value => value + 1);
    }}>Reload proposals</button>
    {busy ? <p role="status">Loading proposals…</p> : message ? <p role="alert">{message}</p>
      : !records.length && <p>No saved proposals for this incident.</p>}
    {records.map(record => <article key={record.id} className="opt-choice">
      <strong>{record.offer} units · {record.status}</strong>
      <p>{record.source_id} → {record.destination_id} · {new Date(record.created_at).toLocaleString()}</p>
      <p>{record.daily_use}/day × {record.days} days · Reserve {record.reserve} · Capacity {record.capacity}</p>
      <p>Projected source {record.source_after} · Destination {record.destination_after} of {record.target} · Gap {record.remaining_gap}</p>
      {record.status === "pending" && (["approved","rejected"] as const).map(status =>
        <button key={status} disabled={busy} className="opt-link" onClick={() => update({record, status})}>
          {status === "approved" ? "Approve" : "Reject"}</button>)}
    </article>)}
  </section>;
}
