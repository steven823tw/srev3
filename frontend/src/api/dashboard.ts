import { httpClient } from "./client";

// ─── Types ────────────────────────────────────────────────────

export interface DashboardStats {
  total_platforms: number;
  connected_platforms: number;
  total_assets: number;
  running_assets: number;
  stopped_assets: number;
  active_alerts: number;
  pending_operations: number;
  completed_operations_24h: number;
}

export interface DashboardOverview {
  stats: DashboardStats;
  assets_by_type: Array<{ asset_type: string; count: number }>;
  alerts_by_severity: Array<{ severity: string; count: number }>;
  platform_health: Array<{
    id: number;
    name: string;
    health: "healthy" | "warning" | "critical" | "unknown";
    vm_count: number;
  }>;
  recent_operations: RecentOperation[];
}

export interface RecentOperation {
  id: number;
  title: string;
  status: string;
  created_at: string;
  created_by: string | null;
}

// ─── API Calls ────────────────────────────────────────────────

/** 获取仪表盘总览数据 */
export async function getDashboardOverview(): Promise<DashboardOverview> {
  const [overview, recentOps, platformHealth] = await Promise.all([
    httpClient.get("/dashboard/overview"),
    httpClient.get("/dashboard/recent-operations?limit=5"),
    httpClient.get("/platforms/inventory/summary").catch(() => null),
  ]);

  const ov = overview?.data ?? overview;
  const ops = recentOps?.data ?? recentOps;
  const ph = platformHealth?.data ?? platformHealth;

  return {
    stats: {
      total_platforms: ov.total_platforms ?? 0,
      connected_platforms: ov.connected_platforms ?? 0,
      total_assets: ov.total_assets ?? 0,
      running_assets: ov.running_assets ?? 0,
      stopped_assets: ov.stopped_assets ?? 0,
      active_alerts: ov.active_alerts ?? 0,
      pending_operations: ov.pending_operations ?? 0,
      completed_operations_24h: ov.completed_operations_24h ?? 0,
    },
    assets_by_type: ov.assets_by_type ?? [],
    alerts_by_severity: ov.alerts_by_severity ?? [],
    platform_health: ph?.platforms?.map((p: any) => ({
      id: p.id,
      name: p.name,
      health: p.connected ? "healthy" : "unknown",
      vm_count: p.vm_count ?? 0,
    })) ?? [],
    recent_operations: ops?.items ?? [],
  };
}
