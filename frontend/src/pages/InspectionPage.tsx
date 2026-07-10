import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Play,
  Filter,
  Clock,
  Ticket,
  TrendingUp,
  Loader2,
  ChevronRight,
} from "lucide-react";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Table } from "@/components/ui/Table";
import type { Column } from "@/components/ui/Table";
import { Tabs } from "@/components/ui/Tabs";
import { Modal } from "@/components/ui/Modal";
import { cn } from "@/utils/cn";
import {
  runInspection,
  getInspectionResults,
  getCheckUnits,
  getHealthScore,
  getInspectionRuns,
  getInspectionTickets,
} from "@/api/inspection";
import type { CheckResult, CheckUnit, HealthScore, InspectionRun, Ticket as InspectionTicket } from "@/types";
import type { PaginatedResponse, ResultFilters } from "@/api/inspection";

// ─── Severity Badge ─────────────────────────────────────────────

const severityBadgeVariant: Record<string, "red" | "yellow" | "blue" | "green" | "gray"> = {
  pass: "green",
  warning: "yellow",
  critical: "red",
  error: "red",
  skipped: "gray",
};

const statusLabel: Record<string, string> = {
  pass: "通过",
  warning: "警告",
  critical: "严重",
  error: "错误",
  skipped: "跳过",
};

// ─── Health Score Circle (SVG) ──────────────────────────────────

function HealthScoreCircle({ score, size = 140 }: { score: number; size?: number }) {
  const radius = (size - 16) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;
  const cx = size / 2;
  const cy = size / 2;

  const color =
    score >= 80 ? "#16a34a" : score >= 60 ? "#eab308" : "#dc2626";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={cx} cy={cy} r={radius} fill="none" stroke="#e5e7eb" strokeWidth={10} />
        <circle
          cx={cx}
          cy={cy}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={10}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-700"
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className="text-3xl font-bold text-gray-900">{score}</span>
        <span className="text-xs text-gray-500">/ 100</span>
      </div>
    </div>
  );
}

// ─── Platform Options ───────────────────────────────────────────

const PLATFORM_OPTIONS = [
  { label: "FusionCompute", value: "fusioncompute" },
  { label: "vSphere", value: "vsphere" },
  { label: "KVM", value: "kvm" },
  { label: "FusionSphere", value: "fusionsphere" },
  { label: "OpenStack", value: "openstack" },
];

const CATEGORY_OPTIONS = [
  { label: "安全合规", value: "security" },
  { label: "资源利用", value: "resource" },
  { label: "可用性", value: "availability" },
  { label: "性能", value: "performance" },
  { label: "CPU", value: "cpu" },
  { label: "内存", value: "memory" },
  { label: "存储", value: "storage" },
  { label: "网络", value: "network" },
];

const SCOPE_OPTIONS = [
  { label: "全部平台", value: "all" },
  { label: "虚拟机集群", value: "cluster" },
  { label: "单个平台", value: "platform" },
];

// ─── Run Status Badge ───────────────────────────────────────────

const runStatusVariant: Record<string, "green" | "blue" | "red" | "gray"> = {
  completed: "green",
  running: "blue",
  failed: "red",
  pending: "gray",
};

const runStatusLabel: Record<string, string> = {
  completed: "已完成",
  running: "运行中",
  failed: "失败",
  pending: "等待中",
};

// ─── Main Page ──────────────────────────────────────────────────

export default function InspectionPage() {
  const queryClient = useQueryClient();

  // Tab state
  const [activeTab, setActiveTab] = useState("results");

  // Run inspection dialog
  const [showRunModal, setShowRunModal] = useState(false);
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>([]);
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [selectedScope, setSelectedScope] = useState<string>("all");

  // Filters
  const [resultFilters, setResultFilters] = useState<ResultFilters>({});
  const [currentPage, setCurrentPage] = useState(1);

  // ─── Queries ────────────────────────────────────────────────

  const healthScoreQuery = useQuery<HealthScore>({
    queryKey: ["inspection-health-score"],
    queryFn: getHealthScore,
    placeholderData: {
      total_score: 0,
      grade: "N/A",
      platforms: {},
      total_checks: 0,
      passed: 0,
      warnings: 0,
      criticals: 0,
      errors: 0,
      last_run_at: null,
    } as HealthScore,
  });

  const inspectionRunsQuery = useQuery<PaginatedResponse<InspectionRun>>({
    queryKey: ["inspection-runs"],
    queryFn: () => getInspectionRuns({ limit: 10 }),
  });

  const checkResultsQuery = useQuery<PaginatedResponse<CheckResult>>({
    queryKey: ["inspection-results", currentPage, resultFilters],
    queryFn: () => getInspectionResults(undefined, { ...resultFilters, limit: 50, offset: (currentPage - 1) * 50 }),
  });

  const checkUnitsQuery = useQuery<CheckUnit[]>({
    queryKey: ["check-units"],
    queryFn: () => getCheckUnits(),
  });

  const ticketsQuery = useQuery<PaginatedResponse<InspectionTicket>>({
    queryKey: ["inspection-tickets"],
    queryFn: () => getInspectionTickets(),
  });

  // ─── Mutations ──────────────────────────────────────────────

  const runMutation = useMutation({
    mutationFn: () => runInspection(selectedPlatforms, selectedCategories, selectedScope),
    onSuccess: () => {
      setShowRunModal(false);
      setSelectedPlatforms([]);
      setSelectedCategories([]);
      setSelectedScope("all");
      queryClient.invalidateQueries({ queryKey: ["inspection-results"] });
      queryClient.invalidateQueries({ queryKey: ["inspection-runs"] });
      queryClient.invalidateQueries({ queryKey: ["inspection-health-score"] });
    },
  });

  // ─── Derived data ────────────────────────────────────────────

  const healthData = healthScoreQuery.data;
  const latestRun = inspectionRunsQuery.data?.items?.[0];
  const results = checkResultsQuery.data?.items ?? [];
  const checkUnits = checkUnitsQuery.data ?? [];
  const tickets = ticketsQuery.data?.items ?? [];

  // ─── Column definitions ─────────────────────────────────────

  const resultColumns: Column<CheckResult>[] = [
    {
      key: "check",
      title: "检查项",
      render: (row) => (
        <span className="font-medium text-gray-900">
          {row.check_unit_id ?? "—"}
        </span>
      ),
    },
    {
      key: "platform",
      title: "平台",
      render: (row) => (
        <Badge variant="blue">{row.target_type ?? "—"}</Badge>
      ),
    },
    {
      key: "target",
      title: "目标",
      render: (row) => (
        <span className="text-gray-600">{row.target_name ?? "—"}</span>
      ),
    },
    {
      key: "status",
      title: "状态",
      render: (row) => (
        <Badge variant={severityBadgeVariant[row.status] ?? "gray"}>
          {statusLabel[row.status] ?? row.status}
        </Badge>
      ),
    },
    {
      key: "value",
      title: "检测结果",
      render: (row) => (
        <span className="font-mono text-sm text-gray-700">
          {row.parsed_value != null ? row.parsed_value : "—"}
        </span>
      ),
    },
    {
      key: "risk",
      title: "阈值",
      render: (row) => (
        <span className="text-xs text-gray-500">
          {row.threshold_warn != null ? `警告: ${row.threshold_warn}` : "—"}
          {row.threshold_crit != null ? ` / 严重: ${row.threshold_crit}` : ""}
        </span>
      ),
    },
    {
      key: "action",
      title: "操作",
      render: (row) =>
        row.status === "critical" || row.status === "warning" ? (
          <button className="text-xs text-primary-600 hover:text-primary-700 flex items-center gap-0.5">
            创建工单 <ChevronRight className="h-3 w-3" />
          </button>
        ) : (
          <span className="text-gray-400">—</span>
        ),
    },
  ];

  const checkUnitColumns: Column<CheckUnit>[] = [
    { key: "name", title: "名称", render: (row) => <span className="font-medium text-gray-900">{row.name}</span> },
    { key: "category", title: "分类", render: (row) => <Badge variant="blue">{row.category}</Badge> },
    { key: "platform", title: "平台", render: (row) => <span className="text-gray-600">{row.platform}</span> },
    { key: "risk_level", title: "风险等级", render: (row) => <Badge variant="yellow">{row.risk_level}</Badge> },
    { key: "default_interval_min", title: "间隔 (分钟)", render: (row) => <span>{row.default_interval_min}</span> },
    { key: "enabled", title: "启用", render: (row) => <Badge variant={row.enabled ? "green" : "gray"}>{row.enabled ? "已启用" : "已禁用"}</Badge> },
  ];

  const ticketColumns: Column<InspectionTicket>[] = [
    { key: "id", title: "工单 ID", render: (row) => <span className="font-mono text-sm text-gray-700">{row.id}</span> },
    { key: "title", title: "标题", render: (row) => <span className="font-medium text-gray-900">{row.title}</span> },
    { key: "risk_level", title: "风险", render: (row) => <Badge variant={row.risk_level === "high" ? "red" : row.risk_level === "medium" ? "yellow" : "blue"}>{row.risk_level}</Badge> },
    { key: "status", title: "状态", render: (row) => <Badge variant="gray">{row.status}</Badge> },
    { key: "platform", title: "平台", render: (row) => <span className="text-gray-600">{row.platform ?? "—"}</span> },
    { key: "created_at", title: "创建时间", render: (row) => <span className="text-xs text-gray-500">{row.created_at ? new Date(row.created_at).toLocaleString("zh-CN") : "—"}</span> },
  ];

  // ─── Loading / Error ────────────────────────────────────────

  if (healthScoreQuery.isLoading && !healthScoreQuery.data) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
          <p className="text-sm text-gray-500">加载巡检数据中…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 页面标题 */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">巡检管理</h1>
          <p className="mt-1 text-sm text-gray-500">查看平台健康状态、运行巡检、管理修复工单</p>
        </div>
        <Button onClick={() => setShowRunModal(true)}>
          <Play className="h-4 w-4" />
          运行巡检
        </Button>
      </div>

      {/* 健康评分 + 概览 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* 健康评分 */}
        <Card className="flex flex-col items-center justify-center gap-4">
          <h3 className="text-sm font-medium text-gray-500">健康评分</h3>
          <HealthScoreCircle score={healthData?.total_score ?? 0} />
          {healthData?.last_run_at && (
            <p className="text-xs text-gray-400">
              上次巡检: {new Date(healthData.last_run_at).toLocaleString("zh-CN")}
            </p>
          )}
        </Card>

        {/* 巡检概览 */}
        <Card className="lg:col-span-2">
          <h3 className="mb-4 text-sm font-medium text-gray-500">巡检概览</h3>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-lg bg-green-50 p-3 text-center">
              <p className="text-2xl font-bold text-green-700">{healthData?.passed ?? 0}</p>
              <p className="mt-1 text-xs text-green-600">通过</p>
            </div>
            <div className="rounded-lg bg-yellow-50 p-3 text-center">
              <p className="text-2xl font-bold text-yellow-700">{healthData?.warnings ?? 0}</p>
              <p className="mt-1 text-xs text-yellow-600">警告</p>
            </div>
            <div className="rounded-lg bg-red-50 p-3 text-center">
              <p className="text-2xl font-bold text-red-700">{healthData?.criticals ?? 0}</p>
              <p className="mt-1 text-xs text-red-600">严重</p>
            </div>
            <div className="rounded-lg bg-gray-50 p-3 text-center">
              <p className="text-2xl font-bold text-gray-700">{healthData?.errors ?? 0}</p>
              <p className="mt-1 text-xs text-gray-600">错误</p>
            </div>
          </div>

          {latestRun && (
            <div className="mt-4 flex items-center gap-3 rounded-lg border border-gray-100 bg-gray-50 p-3">
              <Clock className="h-4 w-4 text-gray-400" />
              <span className="text-sm text-gray-600">最近一次巡检</span>
              <Badge variant={runStatusVariant[latestRun.status] ?? "gray"}>
                {runStatusLabel[latestRun.status] ?? latestRun.status}
              </Badge>
              <span className="ml-auto text-xs text-gray-400">
                {latestRun.created_at ? new Date(latestRun.created_at).toLocaleString("zh-CN") : "—"}
              </span>
            </div>
          )}
        </Card>
      </div>

      {/* Tab 内容 */}
      <div>
        <Tabs
          tabs={[
            { key: "results", label: "巡检结果" },
            { key: "check-units", label: `检查项 (${checkUnits.length})` },
            { key: "tickets", label: `修复工单 (${tickets.length})` },
            { key: "trends", label: "趋势分析" },
          ]}
          activeKey={activeTab}
          onChange={setActiveTab}
        />

        <div className="mt-4">
          {/* ─── Results Tab ─────────────────────────────────── */}
          {activeTab === "results" && (
            <div className="space-y-4">
              {/* Filters */}
              <div className="flex flex-wrap items-center gap-3">
                <div className="flex items-center gap-2">
                  <Filter className="h-4 w-4 text-gray-400" />
                  <select
                    className="rounded-lg border border-gray-200 px-3 py-1.5 text-sm"
                    value={resultFilters.status ?? ""}
                    onChange={(e) => {
                      setResultFilters((f) => ({ ...f, status: e.target.value || undefined }));
                      setCurrentPage(1);
                    }}
                  >
                    <option value="">全部状态</option>
                    <option value="pass">通过</option>
                    <option value="warning">警告</option>
                    <option value="critical">严重</option>
                    <option value="error">错误</option>
                  </select>
                  <select
                    className="rounded-lg border border-gray-200 px-3 py-1.5 text-sm"
                    value={resultFilters.platform ?? ""}
                    onChange={(e) => {
                      setResultFilters((f) => ({ ...f, platform: e.target.value || undefined }));
                      setCurrentPage(1);
                    }}
                  >
                    <option value="">全部平台</option>
                    {PLATFORM_OPTIONS.map((p) => (
                      <option key={p.value} value={p.value}>{p.label}</option>
                    ))}
                  </select>
                </div>
                <Button size="sm" variant="secondary" onClick={() => { setResultFilters({}); setCurrentPage(1); }}>
                  重置
                </Button>
              </div>

              <Table<CheckResult>
                columns={resultColumns}
                data={results}
                rowKey={(r) => r.id}
                loading={checkResultsQuery.isLoading}
                page={currentPage}
                total={checkResultsQuery.data?.total ?? 0}
                onPageChange={setCurrentPage}
              />
            </div>
          )}

          {/* ─── Check Units Tab ─────────────────────────────── */}
          {activeTab === "check-units" && (
            <Table<CheckUnit>
              columns={checkUnitColumns}
              data={checkUnits}
              rowKey={(u) => u.id}
              loading={checkUnitsQuery.isLoading}
            />
          )}

          {/* ─── Tickets Tab ─────────────────────────────────── */}
          {activeTab === "tickets" && (
            <Table<InspectionTicket>
              columns={ticketColumns}
              data={tickets}
              rowKey={(t) => t.id}
              loading={ticketsQuery.isLoading}
            />
          )}

          {/* ─── Trends Tab ──────────────────────────────────── */}
          {activeTab === "trends" && (
            <Card>
              <div className="flex flex-col items-center gap-4 py-12 text-gray-400">
                <TrendingUp className="h-12 w-12" />
                <p className="text-sm">趋势分析功能即将上线</p>
                <p className="text-xs">将在 Sprint 3 中集成 TrendEngine 提供历史趋势与预测分析</p>
              </div>
            </Card>
          )}
        </div>
      </div>

      {/* ─── Run Inspection Modal ───────────────────────────────── */}
      <Modal isOpen={showRunModal} onClose={() => setShowRunModal(false)} title="运行巡检" size="md">
        <div className="space-y-5">
          {/* Scope selection */}
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-700">巡检范围</label>
            <div className="flex flex-wrap gap-2">
              {SCOPE_OPTIONS.map((s) => (
                <button
                  key={s.value}
                  onClick={() => setSelectedScope(s.value)}
                  className={cn(
                    "rounded-lg border px-3 py-1.5 text-sm transition-colors",
                    selectedScope === s.value
                      ? "border-primary-500 bg-primary-50 text-primary-700"
                      : "border-gray-200 text-gray-600 hover:border-gray-300",
                  )}
                >
                  {s.label}
                </button>
              ))}
            </div>
            <p className="mt-1 text-xs text-gray-400">
              {selectedScope === "all" && "巡检所有已接入平台的全部资源"}
              {selectedScope === "cluster" && "按虚拟机集群维度巡检"}
              {selectedScope === "platform" && "选择具体平台进行巡检"}
            </p>
          </div>

          {/* Platform selection - only show when scope is 'platform' */}
          {selectedScope === "platform" && (
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-700">选择平台</label>
            <div className="flex flex-wrap gap-2">
              {PLATFORM_OPTIONS.map((p) => (
                <button
                  key={p.value}
                  onClick={() =>
                    setSelectedPlatforms((prev) =>
                      prev.includes(p.value)
                        ? prev.filter((v) => v !== p.value)
                        : [...prev, p.value],
                    )
                  }
                  className={cn(
                    "rounded-lg border px-3 py-1.5 text-sm transition-colors",
                    selectedPlatforms.includes(p.value)
                      ? "border-primary-500 bg-primary-50 text-primary-700"
                      : "border-gray-200 text-gray-600 hover:border-gray-300",
                  )}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>
          )}

          {/* Category selection */}
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-700">选择分类</label>
            <div className="flex flex-wrap gap-2">
              {CATEGORY_OPTIONS.map((c) => (
                <button
                  key={c.value}
                  onClick={() =>
                    setSelectedCategories((prev) =>
                      prev.includes(c.value)
                        ? prev.filter((v) => v !== c.value)
                        : [...prev, c.value],
                    )
                  }
                  className={cn(
                    "rounded-lg border px-3 py-1.5 text-sm transition-colors",
                    selectedCategories.includes(c.value)
                      ? "border-primary-500 bg-primary-50 text-primary-700"
                      : "border-gray-200 text-gray-600 hover:border-gray-300",
                  )}
                >
                  {c.label}
                </button>
              ))}
            </div>
          </div>

          <p className="text-xs text-gray-400">
            留空表示巡检所有平台和分类
          </p>

          {/* Actions */}
          <div className="flex justify-end gap-3 border-t border-gray-100 pt-4">
            <Button variant="secondary" onClick={() => setShowRunModal(false)}>
              取消
            </Button>
            <Button
              onClick={() => runMutation.mutate()}
              disabled={runMutation.isPending}
            >
              {runMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Play className="h-4 w-4" />
              )}
              开始巡检
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
