// Only the explicit local RDS walkthrough uses the seeded development users.
export function localIdentity(path: string): Record<string, string> {
  if (!import.meta.env.DEV || import.meta.env.MODE !== "local-rds" ||
      import.meta.env.VITE_API_BASE_URL || !["localhost", "127.0.0.1"].includes(location.hostname)) return {};
  if (path === "/api/incidents" || path.startsWith("/api/incidents/")) {
    return { "X-Dev-User-Email": "incident.officer@example.test" };
  }
  if (path === "/api/predictions/shortage" || path === "/api/optimization/recommend") {
    return { "X-Dev-User-Email": "warehouse.manager@example.test" };
  }
  return {};
}
