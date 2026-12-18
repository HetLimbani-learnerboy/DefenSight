import { localIdentity } from "../localIdentity";

export type Draft = {
  incident_id: string;
  source_id: string;
  destination_id: string;
  daily_use: number;
  days: number;
  reserve: number;
  capacity: number;
  expected_offer: number;
  expected_target: number;
};
export type Decision = "approved" | "rejected";
export type Proposal = Draft & {
  request_id: string;
  id: string;
  created_at: string;
  status: "pending" | Decision;
  offer: number;
  target: number;
  source_after: number;
  destination_after: number;
  remaining_gap: number;
};

async function request<T>(suffix: string, body?: object): Promise<T> {
  const base = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
  const path = "/api/proposals" + suffix;
  const response = await fetch(base + path, {
    method: body ? "POST" : "GET",
    headers: {"Content-Type":"application/json", ...localIdentity(path)},
    body: body && JSON.stringify(body),
  });
  if (!response.ok) {
    const messages: Record<number,string> = {
      404: "Record unavailable. Check the incident and inventory.",
      409: "The figures or decision changed. Reload proposals and refresh inventory before continuing.",
      422: "Proposal unavailable. Check quantities and eligibility.",
    };
    throw new Error(messages[response.status] || "Service unavailable. Reload or retry.");
  }
  return response.json();
}

export const list = (incident: string) =>
  request<Proposal[]>("?incident_id=" + encodeURIComponent(incident));
export const create = (draft: Draft, request_id: string) =>
  request<Proposal>("", {...draft, request_id});
export const review = (id: string, status: Decision) =>
  request<Proposal>("/" + encodeURIComponent(id) + "/review", {status});
