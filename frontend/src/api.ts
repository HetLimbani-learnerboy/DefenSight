import { localIdentity } from "./localIdentity";
import type { AssessmentInput, Equipment, Incident, IncidentInput, InventoryItem, Summary } from "./types";

const API = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    signal: AbortSignal.timeout(10000),
    ...init,
    headers: { "Content-Type": "application/json", ...localIdentity(path), ...(init?.headers ?? {}) }
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  summary: () => request<Summary>("/api/reports/summary"),
  incidents: () => request<Incident[]>("/api/incidents"),
  createIncident: (data: IncidentInput) =>
    request<Incident>("/api/incidents", { method: "POST", body: JSON.stringify(data) }),
  assess: (id: string, data: AssessmentInput) =>
    request<Incident>(`/api/incidents/${encodeURIComponent(id)}/assessments`, {
      method: "POST", body: JSON.stringify(data)
    }),
  equipment: () => request<Equipment[]>("/api/equipment"),
  createEquipment: (data: Omit<Equipment, "id">) =>
    request<Equipment>("/api/equipment", { method: "POST", body: JSON.stringify(data) }),
  inventory: () => request<InventoryItem[]>("/api/inventory"),
  shortage: (input: {item_name:string; current_stock:number; minimum_stock:number;
    average_daily_use:number; lead_time_days:number}) =>
    request<{recommended_replenishment:number}>("/api/predictions/shortage", {
      method:"POST", body:JSON.stringify(input)
    }),
  audit: () => request<Record<string, unknown>[]>("/api/audit")
};
