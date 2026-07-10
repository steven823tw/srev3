import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  Play, Filter, Clock, Ticket, Loader2, CheckCircle, XCircle, AlertTriangle, RefreshCw, X, Zap, Download, Trash2,
} from "lucide-react";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Table } from "@/components/ui/Table";
import type { Column } from "@/components/ui/Table";
import { Modal } from "@/components/ui/Modal";
import { Tabs } from "@/components/ui/Tabs";
import { LoadingSpinner } from "@/components/ui/LoadingSpinner";
import { EmptyState } from "@/components/ui/EmptyState";
import {
  getHealthScore, runInspection, getInspectionResults,
  getCheckUnits, getInspectionTickets,
} from "@/api/inspection";
import type { HealthScore, CheckUnit, CheckResult } from "@/types";
import type { PaginatedResponse } from "@/api/inspection";
import { cn } from "@/utils/cn";
import { httpClient } from "@/api/client";

// ─── Options ─────────────────────────────────────────────────

const PLATFORM_OPTIONS = [
  { label: "FusionCompute", value: "fusioncompute" },
  { label: "vSphere", value: "vsphere" },
  { label: "KVM", value: "kvm" },
  { label: "OpenStack", value: "openstack" },
];

const CATEGORY_OPTIONS = [
  { label: "CPU", value: "cpu" },
  { label: "内存", value: "memory" },
  { label: "存储", value: "storage" },
  { label: "可用性", value: "availability" },
  { label: "安全合规", value: "security" },
  { label: "资源利用", value: "resource" },
];

const SCOPE_OPTIONS = [
  { label: "全部平台", value: "all" },
  { label: "单个平台", value: "platform" },
];

const DATE_FILTER_OPTIONS = [
  { label: "最新一次", value: "latest" },
  { label: "今天", value: "today" },
  { label: "最近一周", value: "week" },
  { label: "全部", value: "all" },
];

// ─── Colors ──────────────────────────────────────────────────

const RESULT_COLORS: Record<string, string> = {
  pass: "bg-green-100 text-green-700",
  warning: "bg-yellow-100 text-yellow-700",
  critical: "bg-red-100 text-red-700",
  error: "bg-red-100 text-red-700",
  skipped: "bg-gray-100 text-gray-500",
};

const RESULT_LABELS: Record<string, string> = {
  pass: "通过", warning: "警告", critical: "严重", error: "错误", skipped: "跳过",
};

// ─── Timezone helper ─────────────────────────────────────────

function toGMT8(isoStr: string | null | undefined): string {
  if (!isoStr) return "—";
  const d = new Date(isoStr);
  // Add 8 hours for GMT+8
  const gmt8 = new Date(d.getTime() + 8 * 60 * 60 * 1000);
  return gmt8.toISOString().replace("T", " ").substring(0, 19);
}

// ─── Health Score Circle ─────────────────────────────────────

function HealthScoreCircle({ score, size = 140 }: { score: number; size?: number }) {
  const radius = (size - 16) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;
  const cx = size / 2;
  const cy = size / 2;
  const color = score >= 80 ? "#16a34a" : score >= 60 ? "#eab308" : "#dc2626";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={cx} cy={cy} r={radius} fill="none" stroke="#e5e7eb" strokeWidth={10} />
        <circle
          cx={cx} cy={cy} r={radius} fill="none" stroke={color} strokeWidth={10}
          strokeDasharray={circumference} strokeDashoffset={offset}
          strokeLinecap="round" className="transition-all duration-700"
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className="text-3xl font-bold text-gray-900">{score}</span>
        <span className="text-xs text-gray-500">/ 100</span>
      </div>
    </div>
  );
}

// ─── Main Page ───────────────────────────────────────────────

export default function InspectionPage() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("results");
  const [showRunModal, setShowRunModal] = useState(false);
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>([]);
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [selectedScope, setSelectedScope] = useState("all");
  const [currentPage, setCurrentPage] = useState(1);
  const [drillDownStatus, setDrillDownStatus] = useState<string | null>(null);
  const [dateFilter, setDateFilter] = useState("latest");
  const [runResult, setRunResult] = useState<{ success: boolean; message: string } | null>(null);
  const [isRunning, setIsRunning] = useState(false);

  // ─── Queries ────────────────────────────────────────────────

  const { data: healthData, isLoading: healthLoading } = useQuery({
    queryKey: ["inspection-health"],
    queryFn: getHealthScore,
  });

  // Use latest=true for default view, or date filter for history
  const useLatest = dateFilter === "latest";
  const { data: resultsData, isLoading: resultsLoading } = useQuery({
    queryKey: ["inspection-results", currentPage, drillDownStatus, dateFilter],
    queryFn: () => getInspectionResults(undefined, {
      latest: useLatest ? true : undefined,
      status: drillDownStatus ?? undefined,
      page: currentPage,
      page_size: 50,
    }),
  });

  const { data: checkUnits = [] } = useQuery({
    queryKey: ["check-units"],
    queryFn: () => getCheckUnits(),
  });

  const { data: ticketsData } = useQuery({
    queryKey: ["inspection-tickets"],
    queryFn: () => getInspectionTickets(),
  });

  // ─── Mutations ──────────────────────────────────────────────

  const runMutation = useMutation({
    mutationFn: () => runInspection(selectedPlatforms, selectedCategories, selectedScope),
    onMutate: () => {
      setIsRunning(true);
      setRunResult(null);
    },
    onSuccess: (data: any) => {
      setIsRunning(false);
      setShowRunModal(false);
      setSelectedPlatforms([]);
      setSelectedCategories([]);
      setSelectedScope("all");
      setRunResult({
        success: true,
        message: `巡检完成 — 共 ${data?.total_checks ?? 0} 项，通过 ${data?.passed ?? 0}，警告 ${data?.warnings ?? 0}，严重 ${data?.criticals ?? 0}，错误 ${data?.errors ?? 0}，健康分 ${data?.health_score ?? 0}`,
      });
      queryClient.invalidateQueries({ queryKey: ["inspection-results"] });
      queryClient.invalidateQueries({ queryKey: ["inspection-health"] });
      queryClient.invalidateQueries({ queryKey: ["inspection-tickets"] });
      setActiveTab("results");
      setDrillDownStatus(null);
      setDateFilter("latest");
    },
    onError: (err: Error) => {
      setIsRunning(false);
      setRunResult({ success: false, message: `巡检失败: ${err.message}` });
    },
  });

  // HST Deep Inspection mutation
  const hstMutation = useMutation({
    mutationFn: async () => httpClient.post("/inspection/hst-run", {}, { timeout: 300_000 }),
    onMutate: () => {
      setIsRunning(true);
      setRunResult(null);
    },
    onSuccess: (data: any) => {
      setIsRunning(false);
      setRunResult({
        success: true,
        message: `深度巡检完成 — 共 ${data?.total ?? 0} 项检查，通过 ${data?.passed ?? 0}，警告 ${data?.warnings ?? 0}，严重 ${data?.criticals ?? 0}，错误 ${data?.errors ?? 0}，健康分 ${data?.health_score ?? 0}`,
      });
      queryClient.invalidateQueries({ queryKey: ["inspection-results"] });
      queryClient.invalidateQueries({ queryKey: ["inspection-health"] });
      setActiveTab("results");
      setDrillDownStatus(null);
      setDateFilter("latest");
    },
    onError: (err: Error) => {
      setIsRunning(false);
      setRunResult({ success: false, message: `深度巡检失败: ${err.message}` });
    },
  });

  const results = resultsData?.items ?? [];
  const tickets = ticketsData?.items ?? [];
  const totalPages = Math.ceil((resultsData?.total ?? 0) / 50);

  // Per-platform counting from health API (authoritative, not paginated)
  const h = healthData as HealthScore | undefined;
  const platformStats = h?.platforms ?? {};
  const platformLabels: Record<string, string> = {
    fusioncompute: "FusionCompute",
    vsphere: "vSphere",
  }

  if (healthLoading) {
    return <div className="flex h-full items-center justify-center"><LoadingSpinner size="lg" /></div>
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">巡检管理</h1>
          <p className="mt-1 text-sm text-gray-500">平台健康巡检、问题发现、工单修复</p>
        </div>
        <div className="flex gap-3">
          <Button
            onClick={() => setShowRunModal(true)}
            disabled={isRunning}
            className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-semibold text-base rounded-lg shadow-sm"
          >
            {isRunning ? (
              <><Loader2 className="h-5 w-5 mr-2 animate-spin" />巡检中...</>
            ) : (
              <><Play className="h-5 w-5 mr-2" />运行巡检</>
            )}
          </Button>
          <Button
            onClick={() => hstMutation.mutate()}
            disabled={isRunning || hstMutation.isPending}
            className="px-6 py-2.5 bg-purple-600 hover:bg-purple-700 text-white font-semibold text-base rounded-lg shadow-sm"
          >
            {hstMutation.isPending ? (
              <><Loader2 className="h-5 w-5 mr-2 animate-spin" />深度巡检中...</>
            ) : (
              <><Zap className="h-5 w-5 mr-2" />深度巡检</>
            )}
          </Button>
          <Button
            variant="secondary"
            onClick={() => window.open('/api/v1/inspection/report/excel', '_blank')}
            className="px-4 py-2.5 text-sm"
          >
            <Download className="h-4 w-4 mr-1" />Excel
          </Button>
          <Button
            variant="secondary"
            onClick={() => window.open('/api/v1/inspection/report/html', '_blank')}
            className="px-4 py-2.5 text-sm"
          >
            <Download className="h-4 w-4 mr-1" />HTML
          </Button>
          <Button
            variant="secondary"
            onClick={() => navigate('/inspection/history')}
            className="px-4 py-2.5 text-sm"
          >
            <Clock className="h-4 w-4 mr-1" />历史记录
          </Button>
        </div>
      </div>

      {/* Running banner */}
      {isRunning && (
        <div className="rounded-lg bg-blue-50 border border-blue-300 px-5 py-4 flex items-center gap-3 shadow-sm">
          <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
          <div>
            <p className="text-base font-semibold text-blue-800">巡检运行中...</p>
            <p className="text-sm text-blue-600">正在采集 FC/vSphere 数据并分析，约需 30 秒</p>
          </div>
        </div>
      )}

      {/* Result notification */}
      {runResult && (
        <div className={cn(
          "rounded-lg border px-5 py-4 flex items-center justify-between shadow-sm",
          runResult.success ? "bg-green-50 border-green-300" : "bg-red-50 border-red-300",
        )}>
          <div className="flex items-center gap-3">
            {runResult.success ? <CheckCircle className="h-5 w-5 text-green-600" /> : <XCircle className="h-5 w-5 text-red-600" />}
            <span className={cn("text-sm font-medium", runResult.success ? "text-green-800" : "text-red-800")}>
              {runResult.message}
            </span>
          </div>
          <button onClick={() => setRunResult(null)} className="text-gray-400 hover:text-gray-600 p-1">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Health Score + Summary */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="flex flex-col items-center justify-center gap-4">
          <h3 className="text-sm font-medium text-gray-500">健康评分</h3>
          <HealthScoreCircle score={h?.total_score ?? 0} />
          {h?.last_run_at && (
            <p className="text-xs text-gray-400">
              上次巡检: {toGMT8(h.last_run_at)}
            </p>
          )}
        </Card>

        <Card className="lg:col-span-2">
          <h3 className="mb-4 text-sm font-medium text-gray-500">巡检概览</h3>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <button onClick={() => { setDrillDownStatus(drillDownStatus === "pass" ? null : "pass"); setCurrentPage(1); setActiveTab("results"); }}
              className={cn("rounded-lg p-3 text-center transition-all hover:shadow-md cursor-pointer", drillDownStatus === "pass" ? "ring-2 ring-green-500 bg-green-50" : "bg-green-50/50")}>
              <div className="flex items-center justify-center gap-1"><CheckCircle className="h-4 w-4 text-green-600" /><p className="text-2xl font-bold text-green-700">{h?.passed ?? 0}</p></div>
              <p className="mt-1 text-xs text-green-600">通过</p>
            </button>
            <button onClick={() => { setDrillDownStatus(drillDownStatus === "warning" ? null : "warning"); setCurrentPage(1); setActiveTab("results"); }}
              className={cn("rounded-lg p-3 text-center transition-all hover:shadow-md cursor-pointer", drillDownStatus === "warning" ? "ring-2 ring-yellow-500 bg-yellow-50" : "bg-yellow-50/50")}>
              <div className="flex items-center justify-center gap-1"><AlertTriangle className="h-4 w-4 text-yellow-600" /><p className="text-2xl font-bold text-yellow-700">{h?.warnings ?? 0}</p></div>
              <p className="mt-1 text-xs text-yellow-600">警告</p>
            </button>
            <button onClick={() => { setDrillDownStatus(drillDownStatus === "critical" ? null : "critical"); setCurrentPage(1); setActiveTab("results"); }}
              className={cn("rounded-lg p-3 text-center transition-all hover:shadow-md cursor-pointer", drillDownStatus === "critical" ? "ring-2 ring-red-500 bg-red-50" : "bg-red-50/50")}>
              <div className="flex items-center justify-center gap-1"><XCircle className="h-4 w-4 text-red-600" /><p className="text-2xl font-bold text-red-700">{h?.criticals ?? 0}</p></div>
              <p className="mt-1 text-xs text-red-600">严重</p>
            </button>
            <button onClick={() => { setDrillDownStatus(drillDownStatus === "error" ? null : "error"); setCurrentPage(1); setActiveTab("results"); }}
              className={cn("rounded-lg p-3 text-center transition-all hover:shadow-md cursor-pointer", drillDownStatus === "error" ? "ring-2 ring-red-500 bg-red-50" : "bg-red-50/50")}>
              <div className="flex items-center justify-center gap-1"><XCircle className="h-4 w-4 text-red-600" /><p className="text-2xl font-bold text-red-700">{h?.errors ?? 0}</p></div>
              <p className="mt-1 text-xs text-red-600">错误</p>
            </button>
          </div>
          {drillDownStatus && (
            <div className="mt-3 flex items-center gap-2">
              <span className="text-xs text-gray-500">筛选: {RESULT_LABELS[drillDownStatus]}</span>
              <button onClick={() => { setDrillDownStatus(null); setCurrentPage(1); }} className="text-xs text-primary-600 hover:underline">清除筛选</button>
            </div>
          )}
        </Card>
      </div>

      {/* Per-group counting */}
      {Object.keys(platformStats).length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-medium text-gray-500">平台统计</h3>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {Object.entries(platformStats).map(([platform, stats]: [string, any]) => (
              <div key={platform} className="rounded-lg border border-gray-200 p-3">
                <p className="text-sm font-medium text-gray-900 mb-2">{platformLabels[platform] ?? platform}</p>
                <div className="flex items-center gap-3 text-xs">
                  <span className="text-gray-500">共 {stats.total ?? 0}</span>
                  <span className="text-green-600">✓{stats.passed ?? 0}</span>
                  {(stats.warnings ?? 0) > 0 && <span className="text-yellow-600">⚠{stats.warnings}</span>}
                  {(stats.criticals ?? 0) > 0 && <span className="text-red-600">✕{stats.criticals}</span>}
                  {(stats.errors ?? 0) > 0 && <span className="text-red-600">!{stats.errors}</span>}
                  <span className="text-gray-400 ml-1">({stats.score ?? 0}分)</span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Tabs */}
      <Tabs
        tabs={[
          { id: "results", label: `巡检结果 (${resultsData?.total ?? 0})` },
          { id: "check-units", label: `检查项 (${checkUnits.length})` },
          { id: "tickets", label: `修复工单 (${tickets.length})` },
          { id: "schedules", label: "定时巡检" },
        ]}
        activeTab={activeTab}
        onTabChange={(id) => { setActiveTab(id); setDrillDownStatus(null); }}
      />

      {/* Tab Content */}
      <div className="mt-4">
        {/* Results Tab */}
        {activeTab === "results" && (
          <div className="space-y-4">
            {/* Filters */}
            <div className="flex items-center gap-3">
              <Filter className="h-4 w-4 text-gray-400" />
              <select
                className="rounded-lg border border-gray-200 px-3 py-1.5 text-sm"
                value={drillDownStatus ?? ""}
                onChange={(e) => { setDrillDownStatus(e.target.value || null); setCurrentPage(1); }}
              >
                <option value="">全部状态</option>
                <option value="pass">通过</option>
                <option value="warning">警告</option>
                <option value="critical">严重</option>
                <option value="error">错误</option>
              </select>
              <select
                className="rounded-lg border border-gray-200 px-3 py-1.5 text-sm"
                value={dateFilter}
                onChange={(e) => { setDateFilter(e.target.value); setCurrentPage(1); }}
              >
                {DATE_FILTER_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
              <span className="text-sm text-gray-500">共 {resultsData?.total ?? 0} 条</span>
              <Button variant="secondary" size="sm" onClick={() => queryClient.invalidateQueries({ queryKey: ["inspection-results"] })}>
                <RefreshCw className="h-3.5 w-3.5" />
              </Button>
            </div>

            {/* Results table */}
            {results.length === 0 ? (
              <EmptyState icon={CheckCircle} title="暂无巡检结果" description='点击右上角"运行巡检"开始' />
            ) : (
              <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
                <Table columns={resultColumns} data={results} rowKey={(r) => r.id} loading={resultsLoading} />
                {totalPages > 1 && (
                  <div className="flex items-center justify-between border-t border-gray-200 px-4 py-3">
                    <span className="text-sm text-gray-500">第 {currentPage}/{totalPages} 页</span>
                    <div className="flex gap-2">
                      <Button variant="secondary" size="sm" disabled={currentPage <= 1} onClick={() => setCurrentPage(currentPage - 1)}>上一页</Button>
                      <Button variant="secondary" size="sm" disabled={currentPage >= totalPages} onClick={() => setCurrentPage(currentPage + 1)}>下一页</Button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Check Units Tab */}
        {activeTab === "check-units" && (
          <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
            <Table columns={checkUnitColumns} data={checkUnits} rowKey={(u) => u.id} />
          </div>
        )}

        {/* Tickets Tab */}
        {activeTab === "tickets" && (
          tickets.length === 0 ? (
            <EmptyState icon={Ticket} title="暂无修复工单" description="巡检发现问题时会自动创建工单" />
          ) : (
            <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
              <Table columns={ticketColumns} data={tickets} rowKey={(t) => t.id} />
            </div>
          )
        )}

        {/* Schedules Tab */}
        {activeTab === "schedules" && (
          <ScheduleTab />
        )}
      </div>

      {/* Run Modal */}
      <Modal isOpen={showRunModal} onClose={() => setShowRunModal(false)} title="运行巡检" size="md">
        <div className="space-y-5">
          <div>
            <label className="mb-2 block text-sm font-semibold text-gray-800">巡检范围</label>
            <div className="flex flex-wrap gap-2">
              {SCOPE_OPTIONS.map((s) => (
                <button key={s.value} onClick={() => setSelectedScope(s.value)}
                  className={cn("rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors",
                    selectedScope === s.value ? "border-blue-500 bg-blue-50 text-blue-700" : "border-gray-200 text-gray-600 hover:border-gray-300")}>
                  {s.label}
                </button>
              ))}
            </div>
          </div>

          {selectedScope === "platform" && (
            <div>
              <label className="mb-2 block text-sm font-semibold text-gray-800">选择平台</label>
              <div className="flex flex-wrap gap-2">
                {PLATFORM_OPTIONS.map((p) => (
                  <button key={p.value}
                    onClick={() => setSelectedPlatforms((prev) => prev.includes(p.value) ? prev.filter((v) => v !== p.value) : [...prev, p.value])}
                    className={cn("rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors",
                      selectedPlatforms.includes(p.value) ? "border-blue-500 bg-blue-50 text-blue-700" : "border-gray-200 text-gray-600 hover:border-gray-300")}>
                    {p.label}
                  </button>
                ))}
              </div>
            </div>
          )}

          <div>
            <label className="mb-2 block text-sm font-semibold text-gray-800">检查分类（可选）</label>
            <div className="flex flex-wrap gap-2">
              {CATEGORY_OPTIONS.map((c) => (
                <button key={c.value}
                  onClick={() => setSelectedCategories((prev) => prev.includes(c.value) ? prev.filter((v) => v !== c.value) : [...prev, c.value])}
                  className={cn("rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors",
                    selectedCategories.includes(c.value) ? "border-blue-500 bg-blue-50 text-blue-700" : "border-gray-200 text-gray-600 hover:border-gray-300")}>
                  {c.label}
                </button>
              ))}
            </div>
          </div>

          {runMutation.isError && (
            <p className="text-sm text-red-600">{(runMutation.error as Error)?.message ?? "巡检失败"}</p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" onClick={() => setShowRunModal(false)}>取消</Button>
            <Button onClick={() => runMutation.mutate()} disabled={isRunning}
              className="px-6 bg-blue-600 hover:bg-blue-700 text-white font-semibold">
              {isRunning ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Play className="h-4 w-4 mr-2" />}
              开始巡检
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

// ─── Schedule Tab Component ──────────────────────────────────

function ScheduleTab() {
  const queryClient = useQueryClient()
  const [showCreate, setShowCreate] = useState(false)
  const [newSchedule, setNewSchedule] = useState({
    name: "", schedule_type: "daily", schedule_time: "02:00", platforms: "", enabled: true,
  })

  const { data: schedules } = useQuery({
    queryKey: ["inspection-schedules"],
    queryFn: async () => httpClient.get<{ items: any[]; total: number }>("/inspection/schedules"),
  })

  const createMutation = useMutation({
    mutationFn: async (data: any) => httpClient.post("/inspection/schedules", data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["inspection-schedules"] })
      setShowCreate(false)
      setNewSchedule({ name: "", schedule_type: "daily", schedule_time: "02:00", platforms: "", enabled: true })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => httpClient.delete(`/inspection/schedules/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["inspection-schedules"] }),
  })

  const toggleMutation = useMutation({
    mutationFn: async ({ id, enabled }: { id: number; enabled: boolean }) =>
      httpClient.patch(`/inspection/schedules/${id}`, { enabled }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["inspection-schedules"] }),
  })

  const items = schedules?.items ?? []

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <p className="text-sm text-gray-500">配置自动巡检计划，系统将按计划自动执行巡检</p>
        <Button onClick={() => setShowCreate(true)} className="bg-blue-600 hover:bg-blue-700 text-white">
          <Play className="h-4 w-4 mr-1" />新建计划
        </Button>
      </div>

      {items.length === 0 ? (
        <EmptyState icon={Clock} title="暂无定时巡检" description='点击"新建计划"创建自动巡检任务' />
      ) : (
        <div className="space-y-3">
          {items.map((s: any) => (
            <div key={s.id} className="rounded-lg border border-gray-200 p-4 flex items-center justify-between">
              <div>
                <p className="font-medium text-gray-900">{s.name}</p>
                <p className="text-xs text-gray-500 mt-1">
                  {s.schedule_type === "daily" ? "每天" : "每周"} {s.schedule_time}
                  {s.platforms && ` · ${s.platforms}`}
                  {s.last_run_at && ` · 上次: ${new Date(s.last_run_at).toLocaleString("zh-CN")}`}
                  {s.last_run_status && ` (${s.last_run_status})`}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => toggleMutation.mutate({ id: s.id, enabled: !s.enabled })}
                  className={`px-3 py-1 rounded text-xs font-medium ${s.enabled ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-500"}`}
                >
                  {s.enabled ? "已启用" : "已禁用"}
                </button>
                <Button variant="ghost" size="sm" onClick={() => deleteMutation.mutate(s.id)}>
                  <Trash2 className="h-3.5 w-3.5 text-red-500" />
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Modal */}
      <Modal isOpen={showCreate} onClose={() => setShowCreate(false)} title="新建巡检计划" size="md">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">计划名称</label>
            <Input value={newSchedule.name} onChange={(e) => setNewSchedule({ ...newSchedule, name: e.target.value })} placeholder="例如：每日健康巡检" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">执行频率</label>
            <div className="flex gap-2">
              {["daily", "weekly"].map((t) => (
                <button key={t} onClick={() => setNewSchedule({ ...newSchedule, schedule_type: t })}
                  className={cn("rounded-lg border px-3 py-1.5 text-sm font-medium",
                    newSchedule.schedule_type === t ? "border-blue-500 bg-blue-50 text-blue-700" : "border-gray-200 text-gray-600")}>
                  {t === "daily" ? "每天" : "每周"}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">执行时间</label>
            <Input type="time" value={newSchedule.schedule_time} onChange={(e) => setNewSchedule({ ...newSchedule, schedule_time: e.target.value })} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">平台（可选，留空=全部）</label>
            <div className="flex gap-2">
              {["vsphere", "fusioncompute"].map((p) => (
                <button key={p}
                  onClick={() => setNewSchedule({ ...newSchedule, platforms: newSchedule.platforms === p ? "" : p })}
                  className={cn("rounded-lg border px-3 py-1.5 text-sm font-medium",
                    newSchedule.platforms === p ? "border-blue-500 bg-blue-50 text-blue-700" : "border-gray-200 text-gray-600")}>
                  {p === "vsphere" ? "vSphere" : "FusionCompute"}
                </button>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" onClick={() => setShowCreate(false)}>取消</Button>
            <Button onClick={() => createMutation.mutate(newSchedule)} disabled={!newSchedule.name || createMutation.isPending}
              className="bg-blue-600 hover:bg-blue-700 text-white">
              {createMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : null}
              创建
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

// ─── Column definitions ──────────────────────────────────────

const resultColumns: Column<CheckResult>[] = [
  { key: "check", title: "检查项", render: (row) => <span className="font-medium text-gray-900">{row.check_unit_id}</span> },
  { key: "target", title: "目标", render: (row) => <span className="text-gray-600">{row.target_name ?? "—"}</span> },
  {
    key: "status", title: "状态",
    render: (row) => (
      <span className={cn("inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium", RESULT_COLORS[row.status] ?? "bg-gray-100 text-gray-600")}>
        {RESULT_LABELS[row.status] ?? row.status}
      </span>
    ),
  },
  { key: "value", title: "检测值", render: (row) => <span className="font-mono text-sm">{row.parsed_value ?? "—"}</span> },
  { key: "reason", title: "说明", render: (row) => <span className="text-xs text-gray-500 max-w-xs truncate block">{row.reason ?? "—"}</span> },
  { key: "duration", title: "耗时", render: (row) => <span className="text-xs text-gray-400">{row.duration_ms ? `${row.duration_ms}ms` : "—"}</span> },
  { key: "time", title: "时间", render: (row) => <span className="text-xs text-gray-400">{toGMT8(row.created_at)}</span> },
];

const checkUnitColumns: Column<CheckUnit>[] = [
  { key: "name", title: "检查项", render: (row) => <span className="font-medium text-gray-900">{row.name}</span> },
  { key: "platform", title: "平台", render: (row) => <Badge variant="blue">{row.platform}</Badge> },
  { key: "category", title: "分类", render: (row) => <Badge variant="gray">{row.category}</Badge> },
  { key: "target_type", title: "目标类型", render: (row) => <span className="text-sm">{row.target_type}</span> },
  {
    key: "risk_level", title: "风险",
    render: (row) => {
      const colors: Record<string, string> = { low: "bg-green-100 text-green-700", medium: "bg-yellow-100 text-yellow-700", high: "bg-red-100 text-red-700" };
      return <span className={cn("rounded-md px-2 py-0.5 text-[11px] font-medium", colors[row.risk_level] ?? "bg-gray-100 text-gray-600")}>{row.risk_level}</span>;
    },
  },
  { key: "enabled", title: "启用", render: (row) => <Badge variant={row.enabled ? "green" : "gray"}>{row.enabled ? "是" : "否"}</Badge> },
];

const ticketColumns: Column<any>[] = [
  { key: "id", title: "工单 ID", render: (row) => <span className="font-mono text-sm">{row.id}</span> },
  { key: "title", title: "标题", render: (row) => <span className="font-medium">{row.title ?? "—"}</span> },
  { key: "status", title: "状态", render: (row) => <Badge variant="gray">{row.status ?? "—"}</Badge> },
  { key: "created_at", title: "创建时间", render: (row) => <span className="text-xs text-gray-500">{toGMT8(row.created_at)}</span> },
];
