import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bell,
  CheckCircle2,
  Clock,
  Filter,
  Ticket,
  Wrench,
  Loader2,
  X,
  Search,
} from "lucide-react";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Table } from "@/components/ui/Table";
import type { Column } from "@/components/ui/Table";
import { Modal } from "@/components/ui/Modal";
import { cn } from "@/utils/cn";
import {
  getAlerts,
  acknowledgeAlert,
  resolveAlert,
  createTicketFromAlert,
  getAlertStats,
} from "@/api/alerts";
import type { Alert, AlertStats } from "@/api/alerts";

// ─── Severity config ────────────────────────────────────────────

const severityConfig: Record<
  string,
  { label: string; color: "red" | "yellow" | "blue" | "gray"; borderColor: string; bgColor: string }
> = {
  P0: { label: "P0 紧急", color: "red", borderColor: "border-l-red-500", bgColor: "bg-red-50" },
  P1: { label: "P1 严重", color: "red", borderColor: "border-l-red-400", bgColor: "bg-red-50" },
  P2: { label: "P2 警告", color: "yellow", borderColor: "border-l-yellow-500", bgColor: "bg-yellow-50" },
  P3: { label: "P3 信息", color: "blue", borderColor: "border-l-blue-400", bgColor: "bg-blue-50" },
  P4: { label: "P4 低", color: "gray", borderColor: "border-l-gray-400", bgColor: "bg-gray-50" },
};

const statusConfig: Record<string, { label: string; icon: typeof CheckCircle2; variant: "red" | "blue" | "green" | "gray" }> = {
  active: { label: "活跃", icon: AlertTriangle, variant: "red" },
  acknowledged: { label: "已确认", icon: CheckCircle2, variant: "blue" },
  resolved: { label: "已解决", icon: CheckCircle2, variant: "green" },
  suppressed: { label: "已抑制", icon: X, variant: "gray" },
};

// ─── Stats Chip ─────────────────────────────────────────────────

interface StatsChipProps {
  label: string;
  count: number;
  color: "red" | "yellow" | "blue" | "gray";
  active?: boolean;
  onClick?: () => void;
}

const chipColorMap = {
  red: "bg-red-50 text-red-700 border-red-200 hover:bg-red-100",
  yellow: "bg-yellow-50 text-yellow-700 border-yellow-200 hover:bg-yellow-100",
  blue: "bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100",
  gray: "bg-gray-50 text-gray-700 border-gray-200 hover:bg-gray-100",
};

const chipActiveMap = {
  red: "bg-red-600 text-white border-red-600",
  yellow: "bg-yellow-500 text-white border-yellow-500",
  blue: "bg-blue-600 text-white border-blue-600",
  gray: "bg-gray-600 text-white border-gray-600",
};

function StatsChip({ label, count, color, active, onClick }: StatsChipProps) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-medium transition-colors",
        active ? chipActiveMap[color] : chipColorMap[color],
      )}
    >
      <span>{label}</span>
      <span className={cn(
        "rounded-full px-2 py-0.5 text-xs font-bold",
        active ? "bg-white/20" : "bg-white",
      )}>
        {count}
      </span>
    </button>
  );
}

// ─── Alert Card (list item) ─────────────────────────────────────

interface AlertCardProps {
  alert: Alert;
  onAcknowledge: (id: number) => void;
  onCreateTicket: (id: number) => void;
  onResolve: (id: number) => void;
}

function AlertCard({ alert, onAcknowledge, onCreateTicket, onResolve }: AlertCardProps) {
  const sevConfig = severityConfig[alert.severity] ?? severityConfig.P4;
  const statConfig = statusConfig[alert.status] ?? statusConfig.active;
  const StatusIcon = statConfig.icon;

  return (
    <div
      className={cn(
        "flex items-start gap-4 rounded-xl border border-l-4 bg-white p-4 transition-shadow hover:shadow-md",
        sevConfig.borderColor,
      )}
    >
      {/* Severity indicator */}
      <div className={cn("mt-0.5 rounded-lg p-2", sevConfig.bgColor)}>
        <AlertTriangle
          className={cn(
            "h-5 w-5",
            sevConfig.color === "red" && "text-red-500",
            sevConfig.color === "yellow" && "text-yellow-500",
            sevConfig.color === "blue" && "text-blue-500",
            sevConfig.color === "gray" && "text-gray-400",
          )}
        />
      </div>

      {/* Content */}
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <Badge variant={sevConfig.color}>{sevConfig.label}</Badge>
          <Badge variant={statConfig.variant}>{statConfig.label}</Badge>
          {alert.source && <Badge variant="gray">{alert.source}</Badge>}
        </div>
        <h4 className="mt-1.5 font-medium text-gray-900">{alert.title}</h4>
        {alert.description && (
          <p className="mt-0.5 text-sm text-gray-500 line-clamp-2">{alert.description}</p>
        )}
        <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-gray-400">
          <span className="flex items-center gap-1">
            <Clock className="h-3 w-3" />
            {alert.created_at ? new Date(alert.created_at).toLocaleString("zh-CN") : "—"}
          </span>
          {alert.metric_name && (
            <span className="font-mono">
              {alert.metric_name}: {alert.metric_value}
              {alert.threshold && ` (阈值: ${alert.threshold})`}
            </span>
          )}
          {alert.acknowledged_by && (
            <span>确认人: {alert.acknowledged_by}</span>
          )}
        </div>
      </div>

      {/* Actions */}
      <div className="flex shrink-0 items-center gap-2">
        {alert.status === "active" && (
          <Button size="sm" variant="secondary" onClick={() => onAcknowledge(alert.id)}>
            <CheckCircle2 className="h-3.5 w-3.5" />
            确认
          </Button>
        )}
        {(alert.status === "active" || alert.status === "acknowledged") && (
          <Button size="sm" variant="secondary" onClick={() => onCreateTicket(alert.id)}>
            <Ticket className="h-3.5 w-3.5" />
            建单
          </Button>
        )}
        {alert.status !== "resolved" && (
          <Button size="sm" variant="primary" onClick={() => onResolve(alert.id)}>
            <Wrench className="h-3.5 w-3.5" />
            修复
          </Button>
        )}
      </div>
    </div>
  );
}

// ─── Main Page ──────────────────────────────────────────────────

export default function AlertsPage() {
  const queryClient = useQueryClient();

  // Filters
  const [severityFilter, setSeverityFilter] = useState<string | undefined>(undefined);
  const [statusFilter, setStatusFilter] = useState<string | undefined>(undefined);
  const [searchInput, setSearchInput] = useState("");
  const [currentPage, setCurrentPage] = useState(1);

  // Resolve modal
  const [resolveAlertId, setResolveAlertId] = useState<number | null>(null);
  const [resolveNotes, setResolveNotes] = useState("");

  // ─── Queries ────────────────────────────────────────────────

  const statsQuery = useQuery<AlertStats>({
    queryKey: ["alerts-stats"],
    queryFn: getAlertStats,
  });

  const alertsQuery = useQuery({
    queryKey: ["alerts", currentPage, severityFilter, statusFilter, searchInput],
    queryFn: () =>
      getAlerts({
        severity: severityFilter,
        status: statusFilter,
        search: searchInput || undefined,
        page: currentPage,
        page_size: 20,
      }),
  });

  // ─── Mutations ──────────────────────────────────────────────

  const ackMutation = useMutation({
    mutationFn: (id: number) => acknowledgeAlert(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alerts-stats"] });
    },
  });

  const ticketMutation = useMutation({
    mutationFn: (id: number) => createTicketFromAlert(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alerts-stats"] });
    },
  });

  const resolveMutation = useMutation({
    mutationFn: ({ id, notes }: { id: number; notes: string }) => resolveAlert(id, notes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alerts-stats"] });
    },
  });

  // ─── Derived data ────────────────────────────────────────────

  const stats = statsQuery.data;
  const alerts = alertsQuery.data?.items ?? [];
  const totalAlerts = alertsQuery.data?.total ?? 0;

  // ─── Loading state ──────────────────────────────────────────

  if (statsQuery.isLoading && !statsQuery.data) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
          <p className="text-sm text-gray-500">加载告警数据中…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 页面标题 */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">告警管理</h1>
          <p className="mt-1 text-sm text-gray-500">
            查看、确认和解决来自各平台的告警 · 共 {totalAlerts} 条
          </p>
        </div>
      </div>

      {/* 统计芯片 */}
      <div className="flex flex-wrap items-center gap-3">
        <StatsChip
          label="严重"
          count={stats?.by_severity?.critical ?? 0}
          color="red"
          active={severityFilter === "P0"}
          onClick={() => {
            setSeverityFilter(severityFilter === "P0" ? undefined : "P0");
            setCurrentPage(1);
          }}
        />
        <StatsChip
          label="警告"
          count={stats?.by_severity?.warning ?? 0}
          color="yellow"
          active={severityFilter === "P2"}
          onClick={() => {
            setSeverityFilter(severityFilter === "P2" ? undefined : "P2");
            setCurrentPage(1);
          }}
        />
        <StatsChip
          label="信息"
          count={stats?.by_severity?.info ?? 0}
          color="blue"
          active={severityFilter === "P3"}
          onClick={() => {
            setSeverityFilter(severityFilter === "P3" ? undefined : "P3");
            setCurrentPage(1);
          }}
        />

        <div className="mx-2 h-6 w-px bg-gray-200" />

        <StatsChip
          label="活跃"
          count={stats?.by_status?.active ?? 0}
          color="red"
          active={statusFilter === "active"}
          onClick={() => {
            setStatusFilter(statusFilter === "active" ? undefined : "active");
            setCurrentPage(1);
          }}
        />
        <StatsChip
          label="已确认"
          count={stats?.by_status?.acknowledged ?? 0}
          color="blue"
          active={statusFilter === "acknowledged"}
          onClick={() => {
            setStatusFilter(statusFilter === "acknowledged" ? undefined : "acknowledged");
            currentPage !== 1 && setCurrentPage(1);
          }}
        />
        <StatsChip
          label="已解决"
          count={stats?.by_status?.resolved ?? 0}
          color="gray"
          active={statusFilter === "resolved"}
          onClick={() => {
            setStatusFilter(statusFilter === "resolved" ? undefined : "resolved");
            currentPage !== 1 && setCurrentPage(1);
          }}
        />
      </div>

      {/* 搜索和状态过滤 */}
      <div className="flex items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <input
            type="text"
            placeholder="搜索告警标题…"
            value={searchInput}
            onChange={(e) => {
              setSearchInput(e.target.value);
              setCurrentPage(1);
            }}
            className="w-full rounded-lg border border-gray-200 pl-10 pr-4 py-2 text-sm focus:border-primary-300 focus:outline-none focus:ring-2 focus:ring-primary-100"
          />
        </div>
        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-gray-400" />
          <select
            className="rounded-lg border border-gray-200 px-3 py-2 text-sm"
            value={statusFilter ?? ""}
            onChange={(e) => {
              setStatusFilter(e.target.value || undefined);
              setCurrentPage(1);
            }}
          >
            <option value="">全部状态</option>
            <option value="active">活跃</option>
            <option value="acknowledged">已确认</option>
            <option value="resolved">已解决</option>
            <option value="suppressed">已抑制</option>
          </select>
        </div>
        {(severityFilter || statusFilter || searchInput) && (
          <Button
            size="sm"
            variant="ghost"
            onClick={() => {
              setSeverityFilter(undefined);
              setStatusFilter(undefined);
              setSearchInput("");
              setCurrentPage(1);
            }}
          >
            清除筛选
          </Button>
        )}
      </div>

      {/* 告警列表 */}
      {alertsQuery.isLoading ? (
        <div className="flex items-center justify-center py-16">
          <Loader2 className="h-6 w-6 animate-spin text-primary-600" />
          <span className="ml-2 text-sm text-gray-500">加载中…</span>
        </div>
      ) : alerts.length === 0 ? (
        <Card>
          <div className="flex flex-col items-center gap-3 py-16 text-gray-400">
            <Bell className="h-12 w-12" />
            <p className="text-sm">暂无告警</p>
            <p className="text-xs">所有平台运行正常</p>
          </div>
        </Card>
      ) : (
        <div className="space-y-3">
          {alerts.map((alert) => (
            <AlertCard
              key={alert.id}
              alert={alert}
              onAcknowledge={(id) => ackMutation.mutate(id)}
              onCreateTicket={(id) => ticketMutation.mutate(id)}
              onResolve={(id) => {
                setResolveAlertId(id);
                setResolveNotes("");
              }}
            />
          ))}
        </div>
      )}

      {/* 分页 */}
      {alertsQuery.data && alertsQuery.data.pages > 1 && (
        <div className="flex items-center justify-between pt-2">
          <span className="text-sm text-gray-500">
            共 {totalAlerts} 条，第 {currentPage}/{alertsQuery.data.pages} 页
          </span>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="secondary"
              disabled={currentPage <= 1}
              onClick={() => setCurrentPage((p) => p - 1)}
            >
              上一页
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={currentPage >= (alertsQuery.data?.pages ?? 1)}
              onClick={() => setCurrentPage((p) => p + 1)}
            >
              下一页
            </Button>
          </div>
        </div>
      )}

      {/* ─── Resolve Modal ──────────────────────────────────────── */}
      <Modal
        open={resolveAlertId !== null}
        onClose={() => setResolveAlertId(null)}
        title="修复告警"
        size="md"
      >
        <div className="space-y-4">
          <p className="text-sm text-gray-600">
            请描述修复操作和结果，完成后此告警将标记为「已解决」。
          </p>
          <textarea
            value={resolveNotes}
            onChange={(e) => setResolveNotes(e.target.value)}
            placeholder="例如：已重启服务，指标恢复正常…"
            rows={4}
            className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:border-primary-300 focus:outline-none focus:ring-2 focus:ring-primary-100"
          />
          <div className="flex justify-end gap-3 border-t border-gray-100 pt-4">
            <Button variant="secondary" onClick={() => setResolveAlertId(null)}>
              取消
            </Button>
            <Button
              disabled={!resolveNotes.trim() || resolveMutation.isPending}
              onClick={() => {
                if (resolveAlertId != null && resolveNotes.trim()) {
                  resolveMutation.mutate({ id: resolveAlertId, notes: resolveNotes });
                  setResolveAlertId(null);
                  setResolveNotes("");
                }
              }}
            >
              <Wrench className="h-4 w-4" />
              确认修复
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
