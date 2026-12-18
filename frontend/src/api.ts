import type { Equipment, Incident, InventoryItem, Summary } from "./types";

const API = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    signal: AbortSignal.timeout(10000),
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) }
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  summary: () => request<Summary>("/api/reports/summary"),
  incidents: () => request<Incident[]>("/api/incidents"),
  createIncident: (data: Omit<Incident, "id">) =>
    request<Incident>("/api/incidents", { method: "POST", body: JSON.stringify(data) }),
  equipment: () => request<Equipment[]>("/api/equipment"),
  createEquipment: (data: Omit<Equipment, "id">) =>
    request<Equipment>("/api/equipment", { method: "POST", body: JSON.stringify(data) }),
  inventory: () => request<InventoryItem[]>("/api/inventory"),
  audit: () => request<Record<string, unknown>[]>("/api/audit")
};
