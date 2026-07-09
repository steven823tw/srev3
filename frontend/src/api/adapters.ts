/**
 * Adapter functions to transform backend API responses (snake_case)
 * into frontend types (camelCase). This is the translation layer
 * between the Python backend and the TypeScript frontend.
 */

import type { Alert, AlertListResponse } from "@/types/alert";
import type { Asset, AssetListResponse } from "@/types/asset";
import type { Operation, OperationListResponse } from "@/types/operation";
import type { Ticket, TicketListResponse } from "@/types/ticket";
import type { InspectionRun } from "@/types/inspection";
import type { DashboardData } from "@/types";
import type { Severity, AlertStatus } from "@/utils/constants";

// ─── Alert Adapters ────────────────────────────────────────────

interface BackendAlert {
  id: number;
  title: string;
  description: string | null;
  severity: string;
  status: string;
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
  created_at: string;
  updated_at: string;
}

interface BackendAlertList {
  items: BackendAlert[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export function adaptAlert(ba: BackendAlert): Alert {
  return {
    id: String(ba.id),
    title: ba.title,
    description: ba.description ?? "",
    severity: ba.severity as Severity,
    status: ba.status as AlertStatus,
    source: ba.source ?? "unknown",
    resource: "",  // derived from asset_id if available
    resourceId: ba.asset_id != null ? String(ba.asset_id) : "",
    metric: ba.metric_name ?? "",
    value: ba.metric_value ?? "",
    threshold: ba.threshold ?? "",
    triggeredAt: ba.created_at,
    acknowledgedAt: ba.acknowledged_at,
    resolvedAt: ba.resolved_at,
    acknowledgedBy: ba.acknowledged_by,
    tags: [],
  };
}

export function adaptAlertList(bl: BackendAlertList): AlertListResponse {
  const items = bl.items.map(adaptAlert);
  const counts: Record<Severity, number> = { P0: 0, P1: 0, P2: 0, P3: 0, P4: 0 };
  const statusCounts: Record<AlertStatus, number> = { active: 0, acknowledged: 0, resolved: 0 };
  for (const a of bl.items) {
    const s = a.severity as Severity;
    if (s in counts) counts[s]++;
    const st = a.status as AlertStatus;
    if (st in statusCounts) statusCounts[st]++;
  }
  return { items, total: bl.total, counts, statusCounts };
}

// ─── Asset Adapters ────────────────────────────────────────────

interface BackendAsset {
  id: number;
  name: string;
  asset_type: string;
  platform: string;
  status: string;
  ip_address: string | null;
  hostname: string | null;
  location: string | null;
  environment: string | null;
  description: string | null;
  tags: Record<string, unknown> | string | null;
  created_at: string;
  updated_at: string;
}

interface BackendAssetList {
  items: BackendAsset[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export function adaptAsset(ba: BackendAsset): Asset {
  const tagsRaw = ba.tags;
  let tagArr: string[] = [];
  if (typeof tagsRaw === "string") {
    // Handle PowerShell Hashtable string like "@{key=val; key2=val2}"
    const m = tagsRaw.match(/@\{([^}]+)\}/);
    if (m && m[1]) {
      tagArr = m[1].split("; ").map((p) => p.trim()).filter(Boolean);
    }
  } else if (tagsRaw && typeof tagsRaw === "object") {
    tagArr = Object.entries(tagsRaw).map(([k, v]) => `${k}=${v}`);
  }

  return {
    id: String(ba.id),
    name: ba.name,
    type: ba.asset_type as Asset["type"],
    platform: ba.platform as Asset["platform"],
    status: ba.status as Asset["status"],
    ip: ba.ip_address ?? "",
    cluster: ba.hostname ?? "",
    os: "",
    cpu: { used: 0, total: 0, percent: 0 } as Asset["cpu"],
    memory: { used: 0, total: 0, percent: 0 } as Asset["memory"],
    storage: { used: 0, total: 0, percent: 0 } as Asset["storage"],
    tags: tagArr,
    lastSeen: "",
    createdAt: "",
  };
}

export function adaptAssetList(bl: BackendAssetList): AssetListResponse {
  return {
    items: bl.items.map(adaptAsset),
    total: bl.total,
    page: bl.page,
    pageSize: bl.limit,
  };
}

// ─── Operation Adapters ────────────────────────────────────────

interface BackendOperation {
  id: number;
  title: string;
  description: string | null;
  status: string;
  intent: string | null;
  asset_id: number | null;
  created_by: string | null;
  approved_by: string | null;
  approved_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  result_summary: string | null;
  params: Record<string, unknown> | string | null;
  steps: string | null;
  created_at: string;
  updated_at: string;
}

interface BackendOperationList {
  items: BackendOperation[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export function adaptOperation(bo: BackendOperation): Operation {
  return {
    id: String(bo.id),
    title: bo.title,
    description: bo.description ?? "",
    status: (bo.status === "approved" || bo.status === "pending" || bo.status === "running" || bo.status === "completed" || bo.status === "failed" || bo.status === "cancelled") 
      ? bo.status as "pending" | "running" | "completed" | "failed" | "cancelled" : "pending",
    risk: "medium" as "low" | "medium" | "high",
    target: bo.params && typeof bo.params === "string" ? bo.params.replace(/@\{target=([^}]+)\}/, "$1") : (bo.title.includes("for ") ? bo.title.split("for ").pop() ?? "" : ""),
    targetId: bo.asset_id != null ? String(bo.asset_id) : "",
    command: bo.intent ?? "",
    steps: [],
    currentStep: 0,
    startedAt: bo.created_at,
    completedAt: bo.completed_at,
    initiatedBy: bo.created_by ?? "system",
    duration: bo.completed_at && bo.created_at 
      ? Math.floor((new Date(bo.completed_at).getTime() - new Date(bo.created_at).getTime()) / 1000)
      : null,
    tags: [],
  };
}

export function adaptOperationList(bl: BackendOperationList): OperationListResponse {
  return {
    items: bl.items.map(adaptOperation),
    total: bl.total,
  };
}

// ─── Ticket Adapters ──────────────────────────────────────────

interface BackendTicket {
  id: string;
  title: string;
  risk_level: string;
  remediation_type: string;
  status: string;
  category: string | null;
  target_type: string | null;
  target_id: string | null;
  target_name: string | null;
  platform: string | null;
  description: string | null;
  recommended_action: string | null;
  assigned_to: string | null;
  approved_by: string | null;
  playbook_id: string | null;
  retry_count: number;
  verify_passed: boolean | null;
  created_at: string;
  updated_at: string;
}

interface BackendTicketList {
  items: BackendTicket[];
  total: number;
}

export function adaptTicket(bt: BackendTicket): Ticket {
  return {
    id: bt.id,
    title: bt.title,
    risk_level: (bt.risk_level?.toLowerCase() ?? "low") as "low" | "medium" | "high",
    remediation_type: (bt.remediation_type?.toLowerCase() ?? "manual") as "auto" | "confirm" | "manual",
    status: bt.status?.toLowerCase() ?? "",
    category: bt.category,
    target_type: bt.target_type,
    target_id: bt.target_id,
    target_name: bt.target_name,
    platform: bt.platform,
    description: bt.description,
    recommended_action: bt.recommended_action,
    assigned_to: bt.assigned_to,
    approved_by: bt.approved_by,
    playbook_id: bt.playbook_id,
    retry_count: bt.retry_count,
    verify_passed: bt.verify_passed,
    created_at: bt.created_at,
    updated_at: bt.updated_at,
  };
}

export function adaptTicketList(bl: BackendTicketList): TicketListResponse {
  return {
    items: bl.items.map(adaptTicket),
    total: bl.total,
  };
}

// ─── Inspection Adapters ──────────────────────────────────────

interface BackendInspectionRun {
  id: string;
  trigger: string;
  platform: string;
  status: string;
  total_checks: number;
  passed: number;
  warnings: number;
  criticals: number;
  errors: number;
  tickets_created: number;
  health_score: number | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
}

export function adaptInspectionRun(bir: BackendInspectionRun): InspectionRun {
  return {
    id: bir.id,
    trigger: bir.trigger,
    platform: bir.platform,
    status: bir.status,
    total_checks: bir.total_checks,
    passed: bir.passed,
    warnings: bir.warnings,
    criticals: bir.criticals,
    errors: bir.errors,
    tickets_created: bir.tickets_created,
    health_score: bir.health_score,
    started_at: bir.started_at,
    finished_at: bir.finished_at,
    created_at: bir.created_at,
  };
}

// ─── Dashboard Adapter ────────────────────────────────────────

interface BackendDashboardData {
  stats: {
    totalVMs: number;
    totalHosts: number;
    activeAlerts: number;
    runningOperations: number;
  };
  alertDistribution: Array<{ severity: string; count: number }>;
  resourceUsage: Array<{ cluster: string; cpu: number; memory: number; storage: number }>;
  trend: Array<{ date: string; alerts: number; operations: number; cpu: number; memory: number }>;
  recentOperations: Array<{ id: number; title: string; status: string; created_at: string }>;
}

export function adaptDashboardData(bd: BackendDashboardData): DashboardData {
  return {
    stats: {
      totalVMs: bd.stats.totalVMs,
      totalHosts: bd.stats.totalHosts,
      activeAlerts: bd.stats.activeAlerts,
      runningOperations: bd.stats.runningOperations,
    },
    alertDistribution: bd.alertDistribution.map((ad) => ({
      severity: ad.severity,
      count: ad.count,
    })),
    resourceUsage: bd.resourceUsage,
    trend: bd.trend,
    recentOperations: bd.recentOperations.map((ro) => ({
      id: ro.id,
      title: ro.title,
      status: ro.status,
      created_at: ro.created_at,
    })) as unknown as Operation[],
  };
}

