import { useQuery } from '@tanstack/react-query'
import {
  Server,
  ShieldCheck,
  AlertTriangle,
  Monitor,
  ArrowRight,
  ArrowUpRight,
  ArrowDownRight,
  Minus,
  Search,
  Play,
  GitMerge,
  Zap,
  Bell,
} from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { getDashboardOverview } from '@/api/dashboard'
import type { DashboardOverview } from '@/api/dashboard'
import { cn } from '@/utils/cn'
import { useNavigate } from 'react-router-dom'

// ─── Stat Card ────────────────────────────────────────────────

interface StatCardProps {
  title: string
  value: string | number
  icon: React.ReactNode
  trend?: { value: string; direction: 'up' | 'down' | 'stable' }
  color: 'blue' | 'green' | 'red' | 'yellow'
}

const colorMap = {
  blue: 'bg-blue-50 text-blue-600',
  green: 'bg-green-50 text-green-600',
  red: 'bg-red-50 text-red-600',
  yellow: 'bg-yellow-50 text-yellow-600',
}

const trendColorMap = {
  up: 'text-green-600 bg-green-50',
  down: 'text-red-600 bg-red-50',
  stable: 'text-gray-500 bg-gray-50',
}

function StatCard({ title, value, icon, trend, color }: StatCardProps) {
  return (
    <Card>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-sm text-gray-500">{title}</p>
          <p className="mt-1 text-2xl font-bold text-gray-900">{value}</p>
          {trend && (
            <div className={cn('mt-2 inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium', trendColorMap[trend.direction])}>
              {trend.direction === 'up' && <ArrowUpRight className="h-3 w-3" />}
              {trend.direction === 'down' && <ArrowDownRight className="h-3 w-3" />}
              {trend.direction === 'stable' && <Minus className="h-3 w-3" />}
              {trend.value}
            </div>
          )}
        </div>
        <div className={cn('rounded-xl p-3', colorMap[color])}>
          {icon}
        </div>
      </div>
    </Card>
  )
}

// ─── Donut Chart (SVG) ────────────────────────────────────────

interface DonutSegment {
  label: string
  value: number
  percent: number
  color: string
}

function DonutChart({ segments }: { segments: DonutSegment[] }) {
  const total = segments.reduce((s, seg) => s + seg.value, 0)
  const radius = 60
  const strokeWidth = 24
  const cx = 80
  const cy = 80
  const circumference = 2 * Math.PI * radius

  let cumulativeOffset = 0

  return (
    <div className="flex flex-col items-center gap-4 sm:flex-row sm:gap-6">
      <svg width="160" height="160" viewBox="0 0 160 160" className="-rotate-90">
        {segments.map((seg, i) => {
          const segLength = (seg.value / total) * circumference
          const dashArray = `${segLength} ${circumference - segLength}`
          const dashOffset = -cumulativeOffset
          cumulativeOffset += segLength
          return (
            <circle
              key={i}
              cx={cx}
              cy={cy}
              r={radius}
              fill="none"
              stroke={seg.color}
              strokeWidth={strokeWidth}
              strokeDasharray={dashArray}
              strokeDashoffset={dashOffset}
              className="transition-all duration-500"
            />
          )
        })}
        <text x={cx} y={cy} textAnchor="middle" dominantBaseline="central" className="rotate-90 origin-center" fontSize="20" fontWeight="bold" fill="#1f2937">
          {total}
        </text>
      </svg>
      <div className="flex flex-col gap-2">
        {segments.map((seg, i) => (
          <div key={i} className="flex items-center gap-2 text-sm">
            <span className="inline-block h-3 w-3 rounded-full" style={{ backgroundColor: seg.color }} />
            <span className="text-gray-600">{seg.label}</span>
            <span className="ml-auto font-medium text-gray-900">
              {seg.value} ({seg.percent.toFixed(0)}%)
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

// ─── Status Distribution Bars ─────────────────────────────────

const statusColorMap: Record<string, string> = {
  running: 'bg-green-500',
  stopped: 'bg-gray-400',
  error: 'bg-red-500',
  suspended: 'bg-yellow-500',
  vm: 'bg-blue-500',
  host: 'bg-cyan-500',
  storage: 'bg-purple-500',
  network: 'bg-orange-500',
  database: 'bg-pink-500',
  container: 'bg-teal-500',
}

const statusLabelMap: Record<string, string> = {
  running: '运行中',
  stopped: '已停止',
  error: '异常',
  suspended: '已挂起',
  vm: '虚拟机',
  host: '主机',
  storage: '存储',
  network: '网络',
  database: '数据库',
  container: '容器',
}

function StatusBars({ data }: { data: Array<{ status: string; count: number; percent: number }> }) {
  const total = data.reduce((s, d) => s + d.count, 0)
  return (
    <div className="space-y-3">
      {data.map((item) => (
        <div key={item.status} className="flex items-center gap-3">
          <span className="w-16 text-sm text-gray-600">{statusLabelMap[item.status] ?? item.status}</span>
          <div className="flex-1 overflow-hidden rounded-full bg-gray-100 h-3">
            <div
              className={cn('h-full rounded-full transition-all duration-500', statusColorMap[item.status] ?? 'bg-gray-400')}
              style={{ width: `${total > 0 ? (item.count / total) * 100 : 0}%` }}
            />
          </div>
          <span className="w-12 text-right text-sm font-medium text-gray-900">{item.count}</span>
          <span className="w-12 text-right text-xs text-gray-400">{item.percent.toFixed(0)}%</span>
        </div>
      ))}
    </div>
  )
}

// ─── Quick Action Card ────────────────────────────────────────

const platformColorMap: Record<string, string> = {
  vsphere: '#2563eb',
  fusioncompute: '#06b6d4',
  cnware: '#16a34a',
  openstack: '#ea580c',
  kvm: '#9333ea',
}

const quickActions = [
  { label: '运行巡检', icon: Search, color: 'blue', link: '/inspection' },
  { label: '新建迁移', icon: GitMerge, color: 'green', link: '/migration' },
  { label: '执行操作', icon: Zap, color: 'yellow', link: '/operations' },
  { label: '查看告警', icon: Bell, color: 'red', link: '/alerts' },
]

function QuickActionCard() {
  const navigate = useNavigate()
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {quickActions.map((action) => (
        <button
          key={action.label}
          onClick={() => navigate(action.link)}
          className="flex flex-col items-center gap-2 rounded-xl border border-gray-200 p-4 transition-all hover:border-primary-300 hover:bg-primary-50 hover:shadow-sm"
        >
          <div className={cn(
            'rounded-full p-2',
            action.color === 'blue' && 'bg-blue-50 text-blue-600',
            action.color === 'green' && 'bg-green-50 text-green-600',
            action.color === 'yellow' && 'bg-yellow-50 text-yellow-600',
            action.color === 'red' && 'bg-red-50 text-red-600',
          )}>
            <action.icon className="h-5 w-5" />
          </div>
          <span className="text-sm font-medium text-gray-700">{action.label}</span>
        </button>
      ))}
    </div>
  )
}

// ─── Platform Health Card ─────────────────────────────────────

const healthBadgeVariant = {
  healthy: 'green',
  warning: 'yellow',
  critical: 'red',
  unknown: 'gray',
} as const

const healthLabel = {
  healthy: '健康',
  warning: '警告',
  critical: '严重',
  unknown: '未知',
}

// ─── Main Page ────────────────────────────────────────────────

/** 格式化时间为相对时间 */
function formatRelativeTime(isoStr: string): string {
  if (!isoStr) return ''
  const diff = Date.now() - new Date(isoStr).getTime()
  const minutes = Math.floor(diff / 60000)
  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes} 分钟前`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} 小时前`
  const days = Math.floor(hours / 24)
  return `${days} 天前`
}

/** 操作状态映射 */
const opStatusMap: Record<string, { label: string; variant: 'green' | 'blue' | 'red' | 'gray'; dotClass: string }> = {
  completed: { label: '已完成', variant: 'green', dotClass: 'bg-green-500' },
  running: { label: '运行中', variant: 'blue', dotClass: 'bg-blue-500 animate-pulse' },
  failed: { label: '失败', variant: 'red', dotClass: 'bg-red-500' },
  pending: { label: '待执行', variant: 'gray', dotClass: 'bg-gray-400' },
}

export default function DashboardPage() {
  const navigate = useNavigate()
  const { data, isLoading, error } = useQuery<DashboardOverview>({
    queryKey: ['dashboard-overview'],
    queryFn: getDashboardOverview,
  })

  if (isLoading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary-200 border-t-primary-600" />
          <p className="text-sm text-gray-500">加载仪表盘数据中…</p>
        </div>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="text-center">
          <p className="text-red-600">加载失败</p>
          <p className="mt-1 text-sm text-gray-500">{(error as Error)?.message ?? '未知错误'}</p>
        </div>
      </div>
    )
  }

  const { stats, assets_by_type, alerts_by_severity, platform_health, recent_operations } = data

  // 资产类型分布 → 状态条
  const totalAssets = assets_by_type.reduce((s, a) => s + a.count, 0)
  const assetDistribution = assets_by_type.map(a => ({
    status: a.asset_type,
    count: a.count,
    percent: totalAssets > 0 ? (a.count / totalAssets) * 100 : 0,
  }))

  // 告警严重级别分布 → 饼图
  const totalAlerts = alerts_by_severity.reduce((s, a) => s + a.count, 0)
  const severityColors: Record<string, string> = { P0: '#ef4444', P1: '#f97316', P2: '#eab308', P3: '#6b7280', critical: '#ef4444', warning: '#eab308', info: '#3b82f6' }
  const alertDistribution = alerts_by_severity.map(a => ({
    label: a.severity,
    value: a.count,
    percent: totalAlerts > 0 ? (a.count / totalAlerts) * 100 : 0,
    color: severityColors[a.severity] ?? '#6b7280',
  }))

  return (
    <div className="space-y-6">
      {/* 标题 */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">仪表盘</h1>
        <p className="mt-1 text-sm text-gray-500">SRE 平台运行概览</p>
      </div>

      {/* 统计卡片 */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="资产总数"
          value={stats.total_assets}
          icon={<Monitor className="h-6 w-6" />}
          color="blue"
        />
        <StatCard
          title="已连接平台"
          value={stats.connected_platforms}
          icon={<Server className="h-6 w-6" />}
          color="green"
        />
        <StatCard
          title="运行中资产"
          value={stats.running_assets}
          icon={<ShieldCheck className="h-6 w-6" />}
          color="green"
        />
        <StatCard
          title="活跃告警"
          value={stats.active_alerts}
          icon={<AlertTriangle className="h-6 w-6" />}
          color="red"
        />
      </div>

      {/* 图表区域 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* 资产类型分布 */}
        <Card>
          <h3 className="mb-4 text-base font-semibold text-gray-900">资产类型分布</h3>
          {assetDistribution.length > 0 ? (
            <StatusBars data={assetDistribution} />
          ) : (
            <p className="text-sm text-gray-400">暂无数据</p>
          )}
        </Card>

        {/* 告警严重级别分布 */}
        <Card>
          <h3 className="mb-4 text-base font-semibold text-gray-900">告警级别分布</h3>
          {alertDistribution.length > 0 ? (
            <div className="flex justify-center py-2">
              <DonutChart segments={alertDistribution} />
            </div>
          ) : (
            <p className="text-sm text-gray-400">暂无告警</p>
          )}
        </Card>
      </div>

      {/* 快捷操作 + 最近操作 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* 快捷操作 */}
        <Card>
          <h3 className="mb-4 text-base font-semibold text-gray-900">快捷操作</h3>
          <QuickActionCard />
        </Card>

        {/* 最近操作 */}
        <Card>
          <h3 className="mb-4 text-base font-semibold text-gray-900">最近操作</h3>
          <div className="space-y-3">
            {recent_operations.length > 0 ? recent_operations.map((op) => {
              const st = opStatusMap[op.status] ?? opStatusMap.pending
              return (
                <div key={op.id} className="flex items-start gap-3">
                  <div className={cn('mt-1.5 h-2.5 w-2.5 rounded-full', st.dotClass)} />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">{op.title}</p>
                    <p className="text-xs text-gray-400">{formatRelativeTime(op.created_at)}</p>
                  </div>
                  <Badge variant={st.variant}>{st.label}</Badge>
                </div>
              )
            }) : (
              <p className="text-sm text-gray-400">暂无操作记录</p>
            )}
          </div>
        </Card>
      </div>

      {/* 平台健康状态 */}
      <Card>
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-base font-semibold text-gray-900">平台健康状态</h3>
          <button
            onClick={() => navigate('/platforms')}
            className="text-sm text-primary-600 hover:text-primary-700"
          >
            查看全部
          </button>
        </div>
        {platform_health.length > 0 ? (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {platform_health.map((p) => (
              <button
                key={p.id}
                onClick={() => navigate(`/platforms/${p.id}`)}
                className="flex items-center gap-3 rounded-lg border border-gray-200 p-3 text-left transition-colors hover:border-primary-300 hover:bg-primary-50"
              >
                <div
                  className="h-3 w-3 rounded-full"
                  style={{ backgroundColor: platformColorMap[p.name?.toLowerCase()] ?? '#6b7280' }}
                />
                <div className="flex-1 min-w-0">
                  <p className="truncate text-sm font-medium text-gray-900">{p.name}</p>
                  <p className="text-xs text-gray-400">{p.vm_count} VMs</p>
                </div>
                <Badge variant={healthBadgeVariant[p.health]}>{healthLabel[p.health]}</Badge>
              </button>
            ))}
          </div>
        ) : (
          <p className="text-sm text-gray-400">暂无平台数据，请先注册平台</p>
        )}
      </Card>
    </div>
  )
}
