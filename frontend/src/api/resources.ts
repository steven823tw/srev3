import { httpClient } from "./client";

// ─── Types ────────────────────────────────────────────────────

export interface ResourceFilters {
  search?: string;
  platform_id?: string;
  type?: string;
  status?: string;
  page?: number;
  pageSize?: number;
}

export interface Asset {
  id: number;
  name: string;
  asset_type: string;
  platform: string;
  platform_id: number;
  status: string;
  ip_address: string | null;
  cpu: number | null;
  memory: number | null;
  host_name: string | null;
  os: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface ResourceStats {
  total_resources: number;
  by_platform: Array<{ platform: string; count: number }>;
  by_type: Array<{ type: string; count: number }>;
  by_status: Array<{ status: string; count: number }>;
}

// ─── API Calls ────────────────────────────────────────────────

/**
 * 获取资源列表（VM/Host/Datastore）
 *
 * 后端返回 {items, total, page, limit, pages}，直接传给调用方。
 * 参数同时支持 camelCase（前端习惯）和下划线格式（后端字段）。
 */
export async function getResources(
  filters: ResourceFilters = {}
): Promise<PaginatedResponse<Asset>> {
  const params: Record<string, string | number | boolean | undefined> = {};
  if (filters.search) params["search"] = filters.search;
  if (filters.platform_id) params["platform_id"] = filters.platform_id;
  if (filters.type) params["asset_type"] = filters.type;
  if (filters.status) params["status"] = filters.status;
  if (filters.page) params["page"] = filters.page;
  if (filters.pageSize) params["page_size"] = filters.pageSize;
  return httpClient.get<PaginatedResponse<Asset>>("/resources", { params });
}

/** 获取资源统计 */
export async function getResourceStats(): Promise<ResourceStats> {
  return httpClient.get<ResourceStats>("/resources/stats");
}
