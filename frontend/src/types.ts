export type AssessmentEvent = {
  kind: "registration" | "assessment";
  timestamp: string;
  assessment_status: "unassessed" | "under_review" | "verified";
  note: string;
};
export type Incident = {
  history?: AssessmentEvent[];
  revision?: number;
  id: string; title: string; category: string; description: string;
  latitude: number; longitude: number;
  severity: "low" | "medium" | "high" | "critical";
  assessment_status: "unassessed" | "under_review" | "verified";
};
export type IncidentInput = Omit<Incident, "id" | "history" | "revision">;
export type AssessmentInput = {
  assessment_status: "under_review" | "verified";
  note: string;
  revision: number;
};
export type Equipment = {
  id: string; name: string; category: string; warehouse_id: string;
  condition: "healthy" | "monitor" | "maintenance" | "critical";
  health_score: number; serial_number?: string;
};
export type InventoryItem = {
  id: string; warehouse_id: string; item_name: string;
  quantity: number; minimum_stock: number; expiry_date?: string;
};
export type Summary = {
  incident_count: number; open_incidents: number; equipment_count: number;
  maintenance_required: number; inventory_records: number; low_stock_records: number;
  data_mode: string;
};
