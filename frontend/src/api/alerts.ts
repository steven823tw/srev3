/** Alerts API client — SREv4 V2 endpoints. */
import { httpClient } from "./client";

// ─── Types ──────────────────────────────────────────────────────

export interface Alert {
  id: number;
  title: string;
  description: string | null;
  severity: "P0" | "P1" | "P2" | "P3" | "P4";
  status: "active" | "acknowledged" | "resolved" | "suppressed";
  source: string | null;
  asset_id: number | null;
  metric_name: string | null;
  metric_value: string | null;
  threshold: string | null;
  acknowledged_by: string | null;
  acknowledged_at: string | null;
  resolved_by: string | null;
  resolved_at: string | null;
  resolution_notes: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface AlertFilters {
  severity?: string;
  platform_id?: number;
  status?: string;
  search?: string;
  page?: number;
  page_size?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface AlertStats {
  total: number;
  by_severity: { critical: number; warning: number; info: number };
  by_status: { active: number; acknowledged: number; resolved: number; suppressed: number };
}

export interface Ticket {
  id: string;
  title: string;
  status: string;
  created_at: string | null;
}

// ─── API Calls ──────────────────────────────────────────────────

/** 获取告警列表 */
export async function getAlerts(
  filters?: AlertFilters,
): Promise<PaginatedResponse<Alert>> {
  const params: Record<string, string | number | undefined> = {};
  if (filters?.severity) params.severity = filters.severity;
  if (filters?.platform_id != null) params.platform_id = filters.platform_id;
  if (filters?.status) params.status = filters.status;
  if (filters?.search) params.search = filters.search;
  if (filters?.page) params.page = filters.page;
  if (filters?.page_size) params.page_size = filters.page_size;
  return httpClient.get<PaginatedResponse<Alert>>("/alerts", params);
}

/** 确认告警 */
export async function acknowledgeAlert(id: number): Promise<Alert> {
  return httpClient.put<Alert>(`/alerts/${id}/acknowledge`);
}

/** 解决告警 */
export async function resolveAlert(id: number, resolutionNotes: string): Promise<Alert> {
  return httpClient.put<Alert>(`/alerts/${id}/resolve`, {
    resolution_notes: resolutionNotes,
  });
}

/** 从告警创建工单 */
export async function createTicketFromAlert(id: number): Promise<Ticket> {
  return httpClient.post<Ticket>(`/alerts/${id}/create-ticket`);
}

/** 获取告警统计 */
export async function getAlertStats(): Promise<AlertStats> {
  return httpClient.get<AlertStats>("/alerts/stats");
}
