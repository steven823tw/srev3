import { httpClient } from "./client";
import type { Alert, AlertListParams, AlertListResponse } from "@/types/alert";
import type { Severity, AlertStatus } from "@/utils/constants";

const USE_MOCK = true;

export async function getAlerts(params?: AlertListParams): Promise<AlertListResponse> {
  if (USE_MOCK) {
    const { mockAlerts } = await import("./mockData");
    let filtered = [...mockAlerts];
    if (params?.severity) filtered = filtered.filter(a => a.severity === params.severity);
    if (params?.status) filtered = filtered.filter(a => a.status === params.status);
    if (params?.search) {
      const q = params.search.toLowerCase();
      filtered = filtered.filter(a => a.title.toLowerCase().includes(q) || a.resource.toLowerCase().includes(q));
    }
    const counts: Record<Severity, number> = { P0: 0, P1: 0, P2: 0, P3: 0, P4: 0 };
    const statusCounts: Record<AlertStatus, number> = { active: 0, acknowledged: 0, resolved: 0 };
    mockAlerts.forEach(a => { counts[a.severity]++; statusCounts[a.status]++; });
    return { items: filtered, total: filtered.length, counts, statusCounts };
  }
  return httpClient.get<AlertListResponse>("/alerts", params as Record<string, string>);
}

export async function acknowledgeAlert(id: string): Promise<Alert> {
  if (USE_MOCK) {
    const { mockAlerts } = await import("./mockData");
    const alert = mockAlerts.find(a => a.id === id);
    if (!alert) throw new Error("Alert not found");
    return { ...alert, status: "acknowledged", acknowledgedAt: new Date().toISOString(), acknowledgedBy: "current-user" };
  }
  return httpClient.patch<Alert>(`/alerts/${id}/acknowledge`);
}

export async function resolveAlert(id: string): Promise<Alert> {
  if (USE_MOCK) {
    const { mockAlerts } = await import("./mockData");
    const alert = mockAlerts.find(a => a.id === id);
    if (!alert) throw new Error("Alert not found");
    return { ...alert, status: "resolved", resolvedAt: new Date().toISOString() };
  }
  return httpClient.patch<Alert>(`/alerts/${id}/resolve`);
}
