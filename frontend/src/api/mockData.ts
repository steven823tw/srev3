import type { Asset } from "@/types/asset";
import type { Alert } from "@/types/alert";
import type { Operation } from "@/types/operation";
import type { ChatMessage } from "@/types/chat";
import type { DashboardData } from "@/types";

export const mockAssets: Asset[] = [
  { id: "vm-001", name: "web-prod-01", type: "vm", platform: "vmware", status: "online", os: "CentOS 7.9", ip: "10.0.1.11", cluster: "prod-cluster-01", cpu: { used: 45, total: 8, percent: 45 }, memory: { used: 12, total: 32, percent: 37.5 }, storage: { used: 120, total: 500, percent: 24 }, tags: ["production", "web"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2025-01-15T10:00:00Z" },
  { id: "vm-002", name: "db-prod-01", type: "vm", platform: "vmware", status: "warning", os: "Ubuntu 22.04", ip: "10.0.1.12", cluster: "prod-cluster-01", cpu: { used: 88, total: 16, percent: 88 }, memory: { used: 58, total: 64, percent: 90.6 }, storage: { used: 800, total: 1000, percent: 80 }, tags: ["production", "database", "postgresql"], lastSeen: "2026-05-30T08:29:00Z", createdAt: "2025-01-15T10:00:00Z" },
  { id: "vm-003", name: "api-prod-01", type: "vm", platform: "kvm", status: "online", os: "Ubuntu 22.04", ip: "10.0.1.13", cluster: "prod-cluster-02", cpu: { used: 32, total: 8, percent: 32 }, memory: { used: 8, total: 16, percent: 50 }, storage: { used: 60, total: 200, percent: 30 }, tags: ["production", "api"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2025-03-20T14:00:00Z" },
  { id: "vm-004", name: "cache-prod-01", type: "vm", platform: "kvm", status: "online", os: "CentOS 7.9", ip: "10.0.1.14", cluster: "prod-cluster-02", cpu: { used: 15, total: 4, percent: 15 }, memory: { used: 6, total: 8, percent: 75 }, storage: { used: 20, total: 100, percent: 20 }, tags: ["production", "redis"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2025-03-20T14:00:00Z" },
  { id: "vm-005", name: "web-staging-01", type: "vm", platform: "vmware", status: "online", os: "CentOS 7.9", ip: "10.0.2.11", cluster: "staging-cluster", cpu: { used: 20, total: 4, percent: 20 }, memory: { used: 4, total: 8, percent: 50 }, storage: { used: 40, total: 200, percent: 20 }, tags: ["staging", "web"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2025-06-01T09:00:00Z" },
  { id: "vm-006", name: "monitor-01", type: "vm", platform: "fusioncompute", status: "online", os: "Ubuntu 22.04", ip: "10.0.3.11", cluster: "mgmt-cluster", cpu: { used: 55, total: 8, percent: 55 }, memory: { used: 10, total: 16, percent: 62.5 }, storage: { used: 200, total: 500, percent: 40 }, tags: ["management", "monitoring"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2025-02-10T08:00:00Z" },
  { id: "host-001", name: "esxi-prod-01", type: "physical", platform: "vmware", status: "online", os: "ESXi 7.0U3", ip: "10.0.0.11", cluster: "prod-cluster-01", cpu: { used: 65, total: 64, percent: 65 }, memory: { used: 384, total: 512, percent: 75 }, storage: { used: 3000, total: 8000, percent: 37.5 }, tags: ["production", "esxi"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2024-06-01T10:00:00Z" },
  { id: "host-002", name: "esxi-prod-02", type: "physical", platform: "vmware", status: "online", os: "ESXi 7.0U3", ip: "10.0.0.12", cluster: "prod-cluster-01", cpu: { used: 70, total: 64, percent: 70 }, memory: { used: 400, total: 512, percent: 78 }, storage: { used: 4000, total: 8000, percent: 50 }, tags: ["production", "esxi"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2024-06-01T10:00:00Z" },
  { id: "host-003", name: "kvm-prod-01", type: "physical", platform: "kvm", status: "online", os: "Ubuntu 22.04", ip: "10.0.0.13", cluster: "prod-cluster-02", cpu: { used: 45, total: 48, percent: 45 }, memory: { used: 200, total: 256, percent: 78 }, storage: { used: 2000, total: 6000, percent: 33 }, tags: ["production", "kvm"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2024-08-15T10:00:00Z" },
  { id: "host-004", name: "kvm-staging-01", type: "physical", platform: "kvm", status: "offline", os: "Ubuntu 22.04", ip: "10.0.0.14", cluster: "staging-cluster", cpu: { used: 0, total: 32, percent: 0 }, memory: { used: 0, total: 128, percent: 0 }, storage: { used: 500, total: 4000, percent: 12.5 }, tags: ["staging", "kvm"], lastSeen: "2026-05-29T18:00:00Z", createdAt: "2024-08-15T10:00:00Z" },
  { id: "storage-001", name: "SAN-Primary", type: "storage", platform: "vmware", status: "online", os: "N/A", ip: "10.0.0.50", cluster: "prod-cluster-01", cpu: { used: 0, total: 0, percent: 0 }, memory: { used: 0, total: 0, percent: 0 }, storage: { used: 15000, total: 20000, percent: 75 }, tags: ["production", "san"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2024-01-01T10:00:00Z" },
  { id: "storage-002", name: "NAS-Backup", type: "storage", platform: "bare-metal", status: "online", os: "N/A", ip: "10.0.0.51", cluster: "mgmt-cluster", cpu: { used: 0, total: 0, percent: 0 }, memory: { used: 0, total: 0, percent: 0 }, storage: { used: 8000, total: 40000, percent: 20 }, tags: ["backup", "nas"], lastSeen: "2026-05-30T08:30:00Z", createdAt: "2024-01-01T10:00:00Z" },
];

export const mockAlerts: Alert[] = [
  { id: "alert-001", title: "CPU Usage Critical on db-prod-01", description: "CPU exceeded 85% for 15+ min.", severity: "P0", status: "active", source: "prometheus", resource: "db-prod-01", resourceId: "vm-002", metric: "cpu_usage", value: "88%", threshold: "85%", triggeredAt: "2026-05-30T07:45:00Z", acknowledgedAt: null, resolvedAt: null, acknowledgedBy: null, tags: ["cpu", "database"] },
  { id: "alert-002", title: "Memory Critical on db-prod-01", description: "Memory at 90.6%, OOM risk.", severity: "P0", status: "active", source: "prometheus", resource: "db-prod-01", resourceId: "vm-002", metric: "memory_usage", value: "90.6%", threshold: "90%", triggeredAt: "2026-05-30T08:00:00Z", acknowledgedAt: null, resolvedAt: null, acknowledgedBy: null, tags: ["memory", "database"] },
  { id: "alert-003", title: "Disk Warning SAN-Primary", description: "SAN at 75%.", severity: "P1", status: "acknowledged", source: "vcenter", resource: "SAN-Primary", resourceId: "storage-001", metric: "storage_usage", value: "75%", threshold: "80%", triggeredAt: "2026-05-29T14:00:00Z", acknowledgedAt: "2026-05-29T14:30:00Z", resolvedAt: null, acknowledgedBy: "admin", tags: ["storage"] },
  { id: "alert-004", title: "High Memory esxi-prod-02", description: "Memory at 78%.", severity: "P1", status: "active", source: "vcenter", resource: "esxi-prod-02", resourceId: "host-002", metric: "memory_usage", value: "78%", threshold: "75%", triggeredAt: "2026-05-30T06:00:00Z", acknowledgedAt: null, resolvedAt: null, acknowledgedBy: null, tags: ["memory", "esxi"] },
  { id: "alert-005", title: "Network Latency web-staging-01", description: "Latency exceeds 100ms.", severity: "P2", status: "active", source: "prometheus", resource: "web-staging-01", resourceId: "vm-005", metric: "network_latency", value: "120ms", threshold: "100ms", triggeredAt: "2026-05-30T05:30:00Z", acknowledgedAt: null, resolvedAt: null, acknowledgedBy: null, tags: ["network"] },
  { id: "alert-006", title: "NTP Drift kvm-prod-01", description: "NTP drift 500ms.", severity: "P2", status: "acknowledged", source: "zabbix", resource: "kvm-prod-01", resourceId: "host-003", metric: "ntp_drift", value: "500ms", threshold: "100ms", triggeredAt: "2026-05-29T22:00:00Z", acknowledgedAt: "2026-05-29T22:15:00Z", resolvedAt: null, acknowledgedBy: "admin", tags: ["ntp"] },
  { id: "alert-007", title: "SSL Expiring api-prod-01", description: "SSL cert expires in 14 days.", severity: "P3", status: "active", source: "custom", resource: "api-prod-01", resourceId: "vm-003", metric: "ssl_expiry", value: "14 days", threshold: "30 days", triggeredAt: "2026-05-30T00:00:00Z", acknowledgedAt: null, resolvedAt: null, acknowledgedBy: null, tags: ["ssl"] },
  { id: "alert-008", title: "Backup Failed NAS-Backup", description: "Backup job failed.", severity: "P3", status: "resolved", source: "custom", resource: "NAS-Backup", resourceId: "storage-002", metric: "backup_status", value: "failed", threshold: "success", triggeredAt: "2026-05-29T02:00:00Z", acknowledgedAt: "2026-05-29T02:10:00Z", resolvedAt: "2026-05-29T03:00:00Z", acknowledgedBy: "admin", tags: ["backup"] },
  { id: "alert-009", title: "DNS Slow", description: "DNS at 80ms.", severity: "P4", status: "resolved", source: "prometheus", resource: "cache-prod-01", resourceId: "vm-004", metric: "dns_resolution", value: "80ms", threshold: "50ms", triggeredAt: "2026-05-28T16:00:00Z", acknowledgedAt: "2026-05-28T16:05:00Z", resolvedAt: "2026-05-28T17:00:00Z", acknowledgedBy: "admin", tags: ["dns"] },
  { id: "alert-010", title: "Restarts High monitor-01", description: "5 restarts in 1h.", severity: "P4", status: "active", source: "zabbix", resource: "monitor-01", resourceId: "vm-006", metric: "restart_count", value: "5", threshold: "3", triggeredAt: "2026-05-30T07:00:00Z", acknowledgedAt: null, resolvedAt: null, acknowledgedBy: null, tags: ["monitoring"] },
];

export const mockOperations: Operation[] = [
  { id: "op-001", title: "Restart PostgreSQL", description: "Restart to clear connection pool.", status: "completed", risk: "medium", target: "db-prod-01", targetId: "vm-002", command: "systemctl restart postgresql", steps: [{ id: "s1", label: "Drain connections", status: "completed", startedAt: "2026-05-30T06:00:00Z", completedAt: "2026-05-30T06:01:00Z", output: "3 drained", error: null }, { id: "s2", label: "Stop PG", status: "completed", startedAt: "2026-05-30T06:01:00Z", completedAt: "2026-05-30T06:01:30Z", output: "Stopped", error: null }, { id: "s3", label: "Start PG", status: "completed", startedAt: "2026-05-30T06:01:30Z", completedAt: "2026-05-30T06:02:00Z", output: "Started", error: null }, { id: "s4", label: "Verify", status: "completed", startedAt: "2026-05-30T06:02:00Z", completedAt: "2026-05-30T06:02:30Z", output: "OK", error: null }], currentStep: 4, startedAt: "2026-05-30T06:00:00Z", completedAt: "2026-05-30T06:02:30Z", initiatedBy: "admin", duration: 150, tags: ["database"] },
  { id: "op-002", title: "Migrate web-prod-01", description: "Live migrate VM.", status: "running", risk: "low", target: "web-prod-01", targetId: "vm-001", command: "vim-cmd vmsvc/migrate", steps: [{ id: "s1", label: "Pre-checks", status: "completed", startedAt: "2026-05-30T08:15:00Z", completedAt: "2026-05-30T08:15:30Z", output: "Passed", error: null }, { id: "s2", label: "Migrate", status: "running", startedAt: "2026-05-30T08:15:30Z", completedAt: null, output: null, error: null }, { id: "s3", label: "Verify", status: "pending", startedAt: null, completedAt: null, output: null, error: null }], currentStep: 2, startedAt: "2026-05-30T08:15:00Z", completedAt: null, initiatedBy: "admin", duration: null, tags: ["vmware"] },
  { id: "op-003", title: "Security Patch", description: "Apply CVE-2026-1234.", status: "pending", risk: "high", target: "kvm-prod-01", targetId: "host-003", command: "apt-get upgrade -y openssl", steps: [{ id: "s1", label: "Snapshot", status: "pending", startedAt: null, completedAt: null, output: null, error: null }, { id: "s2", label: "Patch", status: "pending", startedAt: null, completedAt: null, output: null, error: null }], currentStep: 0, startedAt: "2026-05-30T09:00:00Z", completedAt: null, initiatedBy: "security-team", duration: null, tags: ["security"] },
  { id: "op-004", title: "Scale API", description: "Scale to 4 replicas.", status: "failed", risk: "medium", target: "api-prod-01", targetId: "vm-003", command: "kubectl scale deployment api --replicas=4", steps: [{ id: "s1", label: "Validate", status: "completed", startedAt: "2026-05-29T20:00:00Z", completedAt: "2026-05-29T20:00:30Z", output: "OK", error: null }, { id: "s2", label: "Scale", status: "failed", startedAt: "2026-05-29T20:00:30Z", completedAt: "2026-05-29T20:01:00Z", output: null, error: "Insufficient quota" }], currentStep: 2, startedAt: "2026-05-29T20:00:00Z", completedAt: "2026-05-29T20:01:00Z", initiatedBy: "devops", duration: 60, tags: ["kubernetes"] },
  { id: "op-005", title: "Cleanup Staging", description: "Remove unused VMs.", status: "completed", risk: "low", target: "web-staging-01", targetId: "vm-005", command: "virsh destroy web-staging-01", steps: [{ id: "s1", label: "Confirm idle", status: "completed", startedAt: "2026-05-28T22:00:00Z", completedAt: "2026-05-28T22:00:15Z", output: "Idle", error: null }, { id: "s2", label: "Destroy", status: "completed", startedAt: "2026-05-28T22:00:15Z", completedAt: "2026-05-28T22:00:30Z", output: "Done", error: null }], currentStep: 2, startedAt: "2026-05-28T22:00:00Z", completedAt: "2026-05-28T22:00:30Z", initiatedBy: "admin", duration: 30, tags: ["cleanup"] },
];

export const mockDashboardData: DashboardData = {
  stats: { totalVMs: 12, totalHosts: 4, activeAlerts: 6, runningOperations: 1 },
  alertDistribution: [{ severity: "P0", count: 2 }, { severity: "P1", count: 2 }, { severity: "P2", count: 2 }, { severity: "P3", count: 2 }, { severity: "P4", count: 2 }],
  resourceUsage: [{ cluster: "prod-cluster-01", cpu: 68, memory: 76, storage: 42 }, { cluster: "prod-cluster-02", cpu: 38, memory: 62, storage: 28 }, { cluster: "staging-cluster", cpu: 20, memory: 50, storage: 20 }, { cluster: "mgmt-cluster", cpu: 55, memory: 62, storage: 30 }],
  trend: [
    { date: "2026-05-24", alerts: 12, operations: 5, cpu: 52, memory: 64 },
    { date: "2026-05-25", alerts: 8, operations: 3, cpu: 48, memory: 62 },
    { date: "2026-05-26", alerts: 15, operations: 7, cpu: 61, memory: 71 },
    { date: "2026-05-27", alerts: 10, operations: 4, cpu: 55, memory: 68 },
    { date: "2026-05-28", alerts: 6, operations: 2, cpu: 44, memory: 59 },
    { date: "2026-05-29", alerts: 9, operations: 6, cpu: 58, memory: 70 },
    { date: "2026-05-30", alerts: 10, operations: 1, cpu: 56, memory: 67 },
  ],
  recentOperations: [] as Operation[],
};
mockDashboardData.recentOperations = mockOperations.slice(0, 5);

export const mockChatMessages: ChatMessage[] = [
  { id: "msg-welcome", role: "assistant", content: "Hello! I am your SRE Engineer Assistant. How can I help you today?", timestamp: "2026-05-30T08:00:00Z" },
];

// Health Score Drilldown Mock Data

export interface PlatformScore {
  platform: string;
  label: string;
  score: number;
  grade: string;
  total: number;
  passed: number;
  warnings: number;
  criticals: number;
}

export interface CheckItem {
  id: string;
  name: string;
  metric: string;
  value: string;
  unit: string;
  threshold: number;
  status: "pass" | "warning" | "critical";
  target: string;
}

export interface MetricTrendPoint {
  date: string;
  value: number;
}

export const mockPlatformScores: PlatformScore[] = [
  { platform: "vsphere", label: "vSphere", score: 81, grade: "B", total: 28, passed: 22, warnings: 4, criticals: 2 },
  { platform: "linux", label: "Linux", score: 74, grade: "C", total: 35, passed: 24, warnings: 7, criticals: 4 },
  { platform: "storage", label: "Storage", score: 85, grade: "B", total: 18, passed: 14, warnings: 3, criticals: 1 },
  { platform: "network", label: "Network", score: 92, grade: "A", total: 22, passed: 20, warnings: 2, criticals: 0 },
];

export const mockPlatformChecks: Record<string, CheckItem[]> = {
  linux: [
    { id: "chk-001", name: "/var Disk Usage", metric: "disk_usage_var", value: "87", unit: "%", threshold: 85, status: "warning", target: "db-prod-01" },
    { id: "chk-002", name: "Swap Usage", metric: "swap_usage", value: "45", unit: "%", threshold: 80, status: "pass", target: "db-prod-01" },
    { id: "chk-003", name: "CPU Load (15m)", metric: "cpu_load", value: "2.3", unit: "", threshold: 8, status: "pass", target: "db-prod-01" },
    { id: "chk-004", name: "Memory Usage", metric: "memory_usage", value: "90.6", unit: "%", threshold: 90, status: "critical", target: "db-prod-01" },
    { id: "chk-005", name: "Root Disk Usage", metric: "disk_usage_root", value: "62", unit: "%", threshold: 80, status: "pass", target: "db-prod-01" },
    { id: "chk-006", name: "SSH Service", metric: "service_ssh", value: "active", unit: "", threshold: 1, status: "pass", target: "db-prod-01" },
    { id: "chk-007", name: "NTP Sync", metric: "ntp_offset", value: "0.5", unit: "ms", threshold: 100, status: "pass", target: "db-prod-01" },
    { id: "chk-008", name: "Open File Descriptors", metric: "fd_usage", value: "12000", unit: "", threshold: 65536, status: "pass", target: "db-prod-01" },
  ],
  vsphere: [
    { id: "chk-v01", name: "Host CPU Usage", metric: "host_cpu", value: "65", unit: "%", threshold: 85, status: "pass", target: "esxi-prod-01" },
    { id: "chk-v02", name: "Host Memory Usage", metric: "host_mem", value: "78", unit: "%", threshold: 85, status: "warning", target: "esxi-prod-02" },
    { id: "chk-v03", name: "vMotion Status", metric: "vmotion", value: "ok", unit: "", threshold: 1, status: "pass", target: "prod-cluster-01" },
    { id: "chk-v04", name: "HA Admission Control", metric: "ha_admission", value: "enabled", unit: "", threshold: 1, status: "pass", target: "prod-cluster-01" },
    { id: "chk-v05", name: "Datastore Usage", metric: "ds_usage", value: "75", unit: "%", threshold: 80, status: "warning", target: "SAN-Primary" },
  ],
  storage: [
    { id: "chk-s01", name: "SAN Volume Usage", metric: "san_vol_usage", value: "75", unit: "%", threshold: 80, status: "warning", target: "SAN-Primary" },
    { id: "chk-s02", name: "NAS Backup Space", metric: "nas_backup", value: "20", unit: "%", threshold: 85, status: "pass", target: "NAS-Backup" },
    { id: "chk-s03", name: "IO Latency", metric: "io_latency", value: "8", unit: "ms", threshold: 20, status: "pass", target: "SAN-Primary" },
    { id: "chk-s04", name: "Replication Lag", metric: "repl_lag", value: "15", unit: "s", threshold: 60, status: "pass", target: "NAS-Backup" },
  ],
  network: [
    { id: "chk-n01", name: "Switch Port Status", metric: "switch_port", value: "up", unit: "", threshold: 1, status: "pass", target: "core-switch-01" },
    { id: "chk-n02", name: "DNS Resolution", metric: "dns_resolution", value: "12", unit: "ms", threshold: 50, status: "pass", target: "cache-prod-01" },
    { id: "chk-n03", name: "Network Latency", metric: "network_latency", value: "15", unit: "ms", threshold: 100, status: "pass", target: "web-staging-01" },
    { id: "chk-n04", name: "SSL Cert Expiry", metric: "ssl_expiry", value: "14", unit: "days", threshold: 30, status: "warning", target: "api-prod-01" },
  ],
};

export function generateMetricTrend(days: number, baseValue: number, variance: number): MetricTrendPoint[] {
  const points: MetricTrendPoint[] = [];
  const now = new Date();
  for (let i = days; i >= 0; i--) {
    const date = new Date(now);
    date.setDate(date.getDate() - i);
    const randomVariance = (Math.random() - 0.5) * variance;
    const trend = Math.sin(i / 10) * (variance * 0.3);
    points.push({
      date: date.toISOString().split("T")[0]!,
      value: Math.round((baseValue + randomVariance + trend) * 10) / 10,
    });
  }
  return points;
}

export const mockDiskUsageTrend = generateMetricTrend(30, 75, 15);

// Trend Prediction Mock Data

export interface PredictionPoint {
  date: string;
  actual?: number;
  predicted?: number;
  upperBound?: number;
  lowerBound?: number;
}

function generatePredictionData(
  historyDays: number,
  forecastDays: number,
  baseValue: number,
  trend: number,
  variance: number
): PredictionPoint[] {
  const points: PredictionPoint[] = [];
  const now = new Date();

  for (let i = historyDays; i >= 0; i--) {
    const date = new Date(now);
    date.setDate(date.getDate() - i);
    const noise = (Math.random() - 0.5) * variance;
    const trendEffect = (historyDays - i) * (trend / historyDays);
    points.push({
      date: date.toISOString().split("T")[0]!,
      actual: Math.round((baseValue + noise + trendEffect) * 10) / 10,
    });
  }

  const lastActual = points[points.length - 1]!.actual ?? baseValue;
  for (let i = 1; i <= forecastDays; i++) {
    const date = new Date(now);
    date.setDate(date.getDate() + i);
    const predictedValue = lastActual + i * (trend / historyDays);
    const confidence = 2 + i * 0.3;
    points.push({
      date: date.toISOString().split("T")[0]!,
      predicted: Math.round(predictedValue * 10) / 10,
      upperBound: Math.round((predictedValue + confidence) * 10) / 10,
      lowerBound: Math.round((predictedValue - confidence) * 10) / 10,
    });
  }

  return points;
}

export const mockCpuPrediction = generatePredictionData(30, 14, 52, 8, 10);
export const mockMemoryPrediction = generatePredictionData(30, 14, 64, 12, 8);
export const mockStoragePrediction = generatePredictionData(30, 14, 42, 6, 5);
export const mockAlertsPrediction = generatePredictionData(30, 14, 8, 3, 4);
