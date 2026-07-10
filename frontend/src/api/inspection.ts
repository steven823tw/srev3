/** Inspection API client — SREv4 V2 endpoints. */
import { httpClient } from "./client";
import type {
  CheckResult,
  CheckUnit,
  HealthScore,
  InspectionRun,
  InspectionRunRequest,
  Ticket,
} from "@/types";

// ─── Aliases for filters ───────────────────────────────────────

export interface ResultFilters {
  run_id?: string;
  check_unit_id?: string;
  status?: string;
  target_name?: string;
  platform?: string;
  category?: string;
  limit?: number;
  offset?: number;
}

export interface TicketFilters {
  status?: string;
  risk_level?: string;
  platform?: string;
  limit?: number;
  offset?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page?: number;
  pages?: number;
}

// ─── API Calls ──────────────────────────────────────────────────

/** 触发巡检 */
export async function runInspection(
  platforms?: string[],
  categories?: string[],
  scope?: string,
): Promise<InspectionRun> {
  const body: Record<string, unknown> = {};
  if (platforms?.length) body.platforms = platforms;
  if (categories?.length) body.categories = categories;
  if (scope && scope !== "all") body.scope = scope;
  // Inspection can take 30+ seconds, use longer timeout
  return httpClient.post<InspectionRun>("/inspection/run", body, { timeout: 120_000 });
}

/** 获取巡检结果列表 */
export async function getInspectionResults(
  runId?: string,
  filters?: ResultFilters & { latest?: boolean; created_after?: string },
): Promise<PaginatedResponse<CheckResult>> {
  const params: Record<string, unknown> = { ...filters };
  if (runId) params.run_id = runId;
  const raw: any = await httpClient.get("/inspection/results", { params });
  // Backend returns {items: [...], total: N, page, page_size}
  if (raw?.items) {
    return { items: raw.items, total: raw.total ?? raw.items.length };
  }
  // Fallback for array response
  const items = Array.isArray(raw) ? raw : [];
  return { items, total: items.length };
}

/** 获取巡检检查项定义 */
export async function getCheckUnits(
  platform?: string,
  category?: string,
): Promise<CheckUnit[]> {
  const params: Record<string, string> = {};
  if (platform) params.platform = platform;
  if (category) params.category = category;
  const raw = await httpClient.get<CheckUnit[]>("/inspection/check-units", params);
  return Array.isArray(raw) ? raw : [];
}

/** 获取健康评分 */
export async function getHealthScore(): Promise<HealthScore> {
  return httpClient.get<HealthScore>("/inspection/health/score");
}

/** 获取巡检记录列表（后端暂无 runs 端点，用 results 替代） */
export async function getInspectionRuns(params?: {
  platform?: string;
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<PaginatedResponse<InspectionRun>> {
  try {
    const raw = await httpClient.get<any>("/inspection/results", params);
    const items = Array.isArray(raw) ? raw : (raw?.items ?? []);
    return { items, total: raw?.total ?? items.length };
  } catch {
    return { items: [], total: 0 };
  }
}

/** 获取修复工单列表 (关联巡检) */
export async function getInspectionTickets(
  filters?: TicketFilters,
): Promise<PaginatedResponse<Ticket>> {
  const params: Record<string, unknown> = { ...filters };
  const raw = await httpClient.get<Ticket[]>("/tickets", params);
  const items = Array.isArray(raw) ? raw : [];
  return { items, total: items.length };
}
