import { httpClient } from "./client";

// ─── Types ────────────────────────────────────────────────────

export interface AuditLog {
  id: number;
  username: string;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  details: string | null;
  ip_address: string | null;
  status: string;
  created_at: string | null;
}

export interface AuditLogListResponse {
  items: AuditLog[];
  total: number;
  page: number;
  page_size: number;
}

// ─── API Calls ────────────────────────────────────────────────

/** List audit logs with optional filters and pagination */
export async function getAuditLogs(params?: {
  username?: string;
  action?: string;
  status?: string;
  resource_type?: string;
  page?: number;
  page_size?: number;
}): Promise<AuditLogListResponse> {
  return httpClient.get("/audit/logs", { params: params ?? {} });
}
