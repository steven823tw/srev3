import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Clock, BarChart3, ArrowRight, Loader2, CheckCircle, XCircle, AlertTriangle, Download } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Table } from "@/components/ui/Table";
import type { Column } from "@/components/ui/Table";
import { LoadingSpinner } from "@/components/ui/LoadingSpinner";
import { EmptyState } from "@/components/ui/EmptyState";
import { httpClient } from "@/api/client";
import { cn } from "@/utils/cn";

interface InspectionRun {
  id: string;
  trigger: string;
  platform: string | null;
  status: string;
  total_checks: number;
  passed: number;
  warnings: number;
  criticals: number;
  errors: number;
  health_score: number;
  started_at: string;
  finished_at: string;
}

interface CheckResult {
  id: string;
  run_id: string;
  check_unit_id: string;
  target_name: string;
  status: string;
  parsed_value: number | null;
  reason: string;
  duration_ms: number;
  created_at: string;
}

const STATUS_COLORS: Record<string, string> = {
  pass: "bg-green-100 text-green-700",
  warning: "bg-yellow-100 text-yellow-700",
  critical: "bg-red-100 text-red-700",
  error: "bg-red-100 text-red-700",
  completed: "bg-green-100 text-green-700",
  running: "bg-blue-100 text-blue-700",
  failed: "bg-red-100 text-red-700",
};

function toGMT8(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return new Date(d.getTime() + 8 * 3600000).toISOString().replace("T", " ").substring(0, 19);
}

function ScoreCircle({ score, size = 60 }: { score: number; size?: number }) {
  const r = (size - 8) / 2;
  const circ = 2 * Math.PI * r;
  const off = circ - (score / 100) * circ;
  const color = score >= 80 ? "#16a34a" : score >= 60 ? "#eab308" : "#dc2626";
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size/2} cy={size/2} r={r} fill="none" stroke="#e5e7eb" strokeWidth={6} />
        <circle cx={size/2} cy={size/2} r={r} fill="none" stroke={color} strokeWidth={6}
          strokeDasharray={circ} strokeDashoffset={off} strokeLinecap="round" />
      </svg>
      <span className="absolute text-sm font-bold text-gray-900">{score}</span>
    </div>
  )
}

export default function InspectionHistoryPage() {
  const [selectedRun, setSelectedRun] = useState<string | null>(null);
  const [compareMode, setCompareMode] = useState(false);
  const [compareRunId, setCompareRunId] = useState<string | null>(null);

  const { data: runs, isLoading } = useQuery({
    queryKey: ["inspection-runs"],
    queryFn: async () => {
      const raw: any = await httpClient.get("/inspection/runs");
      return raw?.items ?? raw ?? [];
    },
  });

  const { data: runDetail } = useQuery({
    queryKey: ["inspection-run-detail", selectedRun],
    queryFn: async () => {
      if (!selectedRun) return null;
      return httpClient.get<any>(`/inspection/runs/${selectedRun}`);
    },
    enabled: !!selectedRun,
  });

  const { data: compareDetail } = useQuery({
    queryKey: ["inspection-run-detail", compareRunId],
    queryFn: async () => {
      if (!compareRunId) return null;
      return httpClient.get<any>(`/inspection/runs/${compareRunId}`);
    },
    enabled: !!compareRunId && compareMode,
  });

  if (isLoading) return <div className="flex h-full items-center justify-center"><LoadingSpinner size="lg" /></div>

  const runList: InspectionRun[] = Array.isArray(runs) ? runs : [];

  // Compute diff between two runs
  const computeDiff = () => {
    if (!runDetail?.results || !compareDetail?.results) return null;
    const oldResults = new Map<string, CheckResult>();
    for (const r of compareDetail.results) {
      oldResults.set(`${r.check_unit_id}|${r.target_name}`, r);
    }
    const newResults = new Map<string, CheckResult>();
    for (const r of runDetail.results) {
      newResults.set(`${r.check_unit_id}|${r.target_name}`, r);
    }

    const fixed: CheckResult[] = [];
    const newFailures: CheckResult[] = [];
    const unchanged: CheckResult[] = [];

    for (const [key, newR] of newResults) {
      const oldR = oldResults.get(key);
      if (!oldR) {
        if (newR.status !== "pass") newFailures.push(newR)
      } else if (oldR.status !== "pass" && newR.status === "pass") {
        fixed.push(newR)
      } else if (oldR.status === "pass" && newR.status !== "pass") {
        newFailures.push(newR)
      } else {
        unchanged.push(newR)
      }
    }

    return { fixed, newFailures, unchanged }
  }

  const diff = compareMode ? computeDiff() : null

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">巡检历史</h1>
          <p className="mt-1 text-sm text-gray-500">查看每次巡检详情，对比巡检结果差异</p>
        </div>
        <div className="flex gap-2">
          {selectedRun && (
            <Button variant="secondary" onClick={() => { setCompareMode(!compareMode); setCompareRunId(null) }}>
              <BarChart3 className="h-4 w-4 mr-1" />
              {compareMode ? "取消对比" : "对比巡检"}
            </Button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Run list */}
        <div className="space-y-3">
          <h3 className="text-sm font-medium text-gray-500">巡检记录</h3>
          {runList.length === 0 ? (
            <EmptyState icon={Clock} title="暂无巡检记录" description="运行巡检后会在这里显示" />
          ) : (
            <div className="space-y-2 max-h-[600px] overflow-y-auto">
              {runList.map((run) => (
                <button
                  key={run.id}
                  onClick={() => { setSelectedRun(run.id); setCompareMode(false); setCompareRunId(null); }}
                  className={cn(
                    "w-full text-left rounded-lg border p-3 transition-all hover:shadow-md",
                    selectedRun === run.id ? "border-primary-500 bg-primary-50" : "border-gray-200",
                  )}
                >
                  <div className="flex items-center justify-between mb-2">
                    <ScoreCircle score={run.health_score} size={48} />
                    <span className={cn("rounded-md px-2 py-0.5 text-[10px] font-medium", STATUS_COLORS[run.status] ?? "bg-gray-100 text-gray-600")}>
                      {run.status}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-gray-500">
                    <span className="text-green-600">✓{run.passed}</span>
                    <span className="text-yellow-600">⚠{run.warnings}</span>
                    <span className="text-red-600">✕{run.criticals}</span>
                    <span className="text-red-600">!{run.errors}</span>
                  </div>
                  <p className="text-xs text-gray-400 mt-1">{toGMT8(run.started_at)}</p>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Run detail / Diff view */}
        <div className="lg:col-span-2 space-y-4">
          {!selectedRun ? (
            <div className="flex h-40 items-center justify-center text-sm text-gray-400">
              ← 选择一条巡检记录查看详情
            </div>
          ) : !runDetail ? (
            <LoadingSpinner size="md" />
          ) : (
            <>
              {/* Run summary */}
              <Card>
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold">巡检详情</h3>
                  <span className="text-xs text-gray-400 font-mono">{runDetail.id?.substring(0, 8)}...</span>
                </div>
                <div className="grid grid-cols-5 gap-3 text-center">
                  <div><p className="text-2xl font-bold">{runDetail.total_checks ?? 0}</p><p className="text-xs text-gray-500">总检查</p></div>
                  <div><p className="text-2xl font-bold text-green-600">{runDetail.passed ?? 0}</p><p className="text-xs text-gray-500">通过</p></div>
                  <div><p className="text-2xl font-bold text-yellow-600">{runDetail.warnings ?? 0}</p><p className="text-xs text-gray-500">警告</p></div>
                  <div><p className="text-2xl font-bold text-red-600">{runDetail.criticals ?? 0}</p><p className="text-xs text-gray-500">严重</p></div>
                  <div><p className="text-2xl font-bold">{runDetail.health_score ?? 0}</p><p className="text-xs text-gray-500">健康分</p></div>
                </div>
                <div className="mt-3 flex gap-4 text-xs text-gray-500">
                  <span>开始: {toGMT8(runDetail.started_at)}</span>
                  <span>结束: {toGMT8(runDetail.finished_at)}</span>
                </div>
              </Card>

              {/* Compare selector */}
              {compareMode && (
                <Card>
                  <h3 className="mb-3 text-sm font-medium text-gray-500">选择对比基准</h3>
                  <div className="flex flex-wrap gap-2">
                    {runList.filter(r => r.id !== selectedRun).slice(0, 5).map((r) => (
                      <button
                        key={r.id}
                        onClick={() => setCompareRunId(r.id)}
                        className={cn(
                          "rounded-lg border px-3 py-1.5 text-xs font-medium",
                          compareRunId === r.id ? "border-blue-500 bg-blue-50 text-blue-700" : "border-gray-200 text-gray-600",
                        )}
                      >
                        {toGMT8(r.started_at)} ({r.health_score}分)
                      </button>
                    ))}
                  </div>
                </Card>
              )}

              {/* Diff results */}
              {compareMode && diff && (
                <Card>
                  <h3 className="mb-3 text-sm font-medium text-gray-500">对比结果</h3>
                  <div className="grid grid-cols-3 gap-3 mb-4">
                    <div className="rounded-lg bg-green-50 p-3 text-center">
                      <p className="text-xl font-bold text-green-700">{diff.fixed.length}</p>
                      <p className="text-xs text-green-600">已修复</p>
                    </div>
                    <div className="rounded-lg bg-red-50 p-3 text-center">
                      <p className="text-xl font-bold text-red-700">{diff.newFailures.length}</p>
                      <p className="text-xs text-red-600">新增问题</p>
                    </div>
                    <div className="rounded-lg bg-gray-50 p-3 text-center">
                      <p className="text-xl font-bold text-gray-700">{diff.unchanged.length}</p>
                      <p className="text-xs text-gray-600">未变化</p>
                    </div>
                  </div>

                  {diff.fixed.length > 0 && (
                    <div className="mb-4">
                      <h4 className="text-sm font-medium text-green-700 mb-2">已修复</h4>
                      {diff.fixed.map((r) => (
                        <div key={r.id} className="flex items-center gap-2 py-1 text-xs">
                          <CheckCircle className="h-3 w-3 text-green-600" />
                          <span className="font-medium">{r.check_unit_id}</span>
                          <span className="text-gray-500">{r.target_name}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {diff.newFailures.length > 0 && (
                    <div>
                      <h4 className="text-sm font-medium text-red-700 mb-2">新增问题</h4>
                      {diff.newFailures.map((r) => (
                        <div key={r.id} className="flex items-center gap-2 py-1 text-xs">
                          <XCircle className="h-3 w-3 text-red-600" />
                          <span className="font-medium">{r.check_unit_id}</span>
                          <span className="text-gray-500">{r.target_name}</span>
                          <span className="text-gray-400">{r.reason}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              )}

              {/* Results table */}
              <Card>
                <h3 className="mb-3 text-sm font-medium text-gray-500">检查结果明细</h3>
                <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
                  <Table
                    columns={resultColumns}
                    data={runDetail.results ?? []}
                    rowKey={(r) => r.id}
                  />
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

const resultColumns: Column<CheckResult>[] = [
  { key: "check", title: "检查项", render: (r) => <span className="font-medium text-gray-900">{r.check_unit_id}</span> },
  { key: "target", title: "目标", render: (r) => <span className="text-gray-600">{r.target_name ?? "—"}</span> },
  {
    key: "status", title: "状态",
    render: (r) => (
      <span className={cn("inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium",
        r.status === "pass" ? "bg-green-100 text-green-700" :
        r.status === "warning" ? "bg-yellow-100 text-yellow-700" :
        "bg-red-100 text-red-700")}>
        {r.status === "pass" ? "通过" : r.status === "warning" ? "警告" : r.status === "critical" ? "严重" : "错误"}
      </span>
    ),
  },
  { key: "value", title: "检测值", render: (r) => <span className="font-mono text-sm">{r.parsed_value ?? "—"}</span> },
  { key: "reason", title: "说明", render: (r) => <span className="text-xs text-gray-500 truncate max-w-xs block">{r.reason ?? "—"}</span> },
  { key: "duration", title: "耗时", render: (r) => <span className="text-xs text-gray-400">{r.duration_ms ? `${r.duration_ms}ms` : "—"}</span> },
]
