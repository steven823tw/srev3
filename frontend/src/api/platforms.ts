import { httpClient } from "./client";

// ─── Types ────────────────────────────────────────────────────

export interface Platform {
  id: number;
  name: string;
  platform_type: string;
  host: string;
  port: number;
  username: string;
  connected: boolean;
  /** 后端字段 health_status 不存在时由 connected 推导 */
  health_status?: string;
  vm_count?: number;
  host_count?: number;
  last_sync_at: string | null;
  created_at: string;
}

export interface PlatformCreateRequest {
  name: string;
  platform_type: string;
  host: string;
  port: number;
  username: string;
  password: string;
}

export interface PlatformListResponse {
  items: Platform[];
  total: number;
}

export interface SyncResult {
  message: string;
  vms_synced?: number;
  hosts_synced?: number;
}

// ─── API Calls ────────────────────────────────────────────────

/** 获取平台列表（合并 inventory summary 的 vm_count/host_count） */
export async function getPlatforms(): Promise<PlatformListResponse> {
  const [list, inventory] = await Promise.all([
    httpClient.get<PlatformListResponse>("/platforms"),
    httpClient.get<any>("/platforms/inventory/summary").catch(() => null),
  ]);

  if (!list?.items) {
    return { items: [], total: 0 };
  }

  const inventoryMap = new Map<number, { vm_count: number; host_count: number }>();
  if (inventory?.platforms) {
    for (const p of inventory.platforms) {
      inventoryMap.set(p.id, { vm_count: p.vm_count ?? 0, host_count: p.host_count ?? 0 });
    }
  }

  const items = list.items.map((p) => ({
    ...p,
    vm_count: inventoryMap.get(p.id)?.vm_count ?? 0,
    host_count: inventoryMap.get(p.id)?.host_count ?? 0,
  }));

  return { items, total: list.total ?? items.length };
}

/** 获取单个平台详情 */
export async function getPlatform(
  id: number
): Promise<Platform> {
  const raw: any = await httpClient.get(`/platforms/${id}`);
  //
  // 后端可能返回 {id, name, ...} 或 {data: {id, name, ...}} 两种格式
  const data = raw && raw.data ? raw.data : raw;
  //
  // 字段适配：把后端可能缺失的字段补齐，让页面无
  // 需关心哪些字段存在哪些不存在。
  return {
    health_status: data.health_status ?? (data.connected ? "healthy" : "unhealthy"),
    vm_count: data.vm_count ?? 0,
    host_count: data.host_count ?? 0,
    capabilities: data.capabilities ?? [],
    ...data,
  } as Platform;
}

/** 创建平台 */
export async function createPlatform(
  data: PlatformCreateRequest
): Promise<Platform> {
  const raw: any = await httpClient.post("/platforms", data);
  return raw && raw.data ? raw.data : raw;
}

/** 删除平台 */
export async function deletePlatform(
  id: number
): Promise<void> {
  return httpClient.delete(`/platforms/${id}`);
}

/** 测试平台连接 */
export async function testPlatformConnection(
  id: number
): Promise<{ success: boolean; version?: string; latency_ms: number; message?: string }> {
  const raw: any = await httpClient.post(`/platforms/${id}/test`);
  return {
    success: raw?.success ?? false,
    version: raw?.version,
    latency_ms: raw?.latency_ms ?? 0,
    message: typeof raw?.error === 'string' ? raw.error : raw?.error?.message ?? raw?.message,
  };
}

/** 同步单个平台 */
export async function syncPlatform(id: number): Promise<SyncResult> {
  return httpClient.post(`/platforms/${id}/sync`);
}

/** 同步所有平台 */
export async function syncAllPlatforms(): Promise<{
  sync_results: unknown[];
  total: number;
}> {
  return httpClient.post("/platforms/sync-all");
}
