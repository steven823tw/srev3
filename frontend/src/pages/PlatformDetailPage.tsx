import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, RefreshCw, Server, Monitor, HardDrive, Search, Loader2, MapPin, Calendar, Zap, Info,
} from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Table } from '@/components/ui/Table'
import type { Column } from '@/components/ui/Table'
import { Pagination } from '@/components/ui/Pagination'
import { getPlatform, syncPlatform, testPlatformConnection } from '@/api/platforms'
import { getResources } from '@/api/resources'
import type { Asset } from '@/api/resources'
import { cn } from '@/utils/cn'

const platformTypeLabel: Record<string, string> = {
  vsphere: 'VMware vSphere',
  fusioncompute: '华为 FusionCompute',
  cnware: 'CNware',
  openstack: 'OpenStack',
  kvm: 'KVM',
}

const STATUS_COLORS: Record<string, string> = {
  running: 'bg-green-100 text-green-700',
  stopped: 'bg-red-100 text-red-700',
  error: 'bg-red-100 text-red-700',
  suspended: 'bg-yellow-100 text-yellow-700',
  normal: 'bg-green-100 text-green-700',
  unknown: 'bg-gray-100 text-gray-600',
}
const STATUS_LABELS: Record<string, string> = {
  running: '运行中', stopped: '已停止', error: '异常', suspended: '已挂起', normal: '正常', unknown: '未知',
}

function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium ${STATUS_COLORS[status] ?? STATUS_COLORS.unknown}`}>
      {STATUS_LABELS[status] ?? status}
    </span>
  )
}

const PAGE_SIZE = 20
type TabKey = 'vms' | 'hosts' | 'datastores'

const TAB_CONFIG: Record<TabKey, { label: string; assetType: string; icon: typeof Monitor }> = {
  vms: { label: '虚拟机', assetType: 'vm', icon: Monitor },
  hosts: { label: '宿主机', assetType: 'host', icon: Server },
  datastores: { label: '数据存储', assetType: 'datastore', icon: HardDrive },
}

function formatMB(mb: unknown): string {
  if (typeof mb !== 'number' || !mb) return '-'
  return mb >= 1024 ? `${(mb / 1024).toFixed(0)} GB` : `${mb} MB`
}

function UsageBar({ percent }: { percent: number }) {
  return (
    <div className="min-w-[80px]">
      <div className="flex justify-between text-xs mb-1">
        <span className={percent > 80 ? 'text-red-600 font-medium' : 'text-gray-600'}>{percent}%</span>
      </div>
      <div className="h-1.5 w-full rounded-full bg-gray-200">
        <div
          className={cn('h-1.5 rounded-full', percent > 80 ? 'bg-red-500' : percent > 60 ? 'bg-yellow-500' : 'bg-green-500')}
          style={{ width: `${Math.min(percent, 100)}%` }}
        />
      </div>
    </div>
  )
}

export default function PlatformDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const platformId = Number(id)

  const [activeTab, setActiveTab] = useState<TabKey>('vms')
  const [searchQuery, setSearchQuery] = useState('')
  const [page, setPage] = useState(1)

  const { data: platform, isLoading: platformLoading, error: platformError } = useQuery({
    queryKey: ['platform', platformId],
    queryFn: () => getPlatform(platformId),
    enabled: !!platformId,
  })

  const { data: resourceData, isLoading: resourceLoading } = useQuery({
    queryKey: ['platform-resources', platformId, activeTab, page, searchQuery],
    queryFn: () => getResources({
      platform_id: String(platformId),
      type: TAB_CONFIG[activeTab].assetType,
      search: searchQuery || undefined,
      page,
      pageSize: PAGE_SIZE,
    }),
    enabled: !!platformId,
  })

  const syncMutation = useMutation({
    mutationFn: () => syncPlatform(platformId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['platform', platformId] })
      queryClient.invalidateQueries({ queryKey: ['platform-resources', platformId] })
    },
  })

  // Auto-sync on page load for real-time data
  useEffect(() => {
    if (platformId && !syncMutation.isPending) {
      syncMutation.mutate()
    }
  }, [platformId])

  const testMutation = useMutation({ mutationFn: () => testPlatformConnection(platformId) })

  if (platformLoading) return <div className="flex h-64 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-primary-600" /></div>
  if (platformError || !platform) return <div className="flex h-64 items-center justify-center text-red-600">{(platformError as Error)?.message ?? '平台不存在'}</div>

  const handleTabChange = (key: string) => {
    setActiveTab(key as TabKey)
    setPage(1)
    setSearchQuery('')
  }

  const totalPages = Math.ceil((resourceData?.total ?? 0) / PAGE_SIZE)
  const columns = getColumns(activeTab)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/platforms')} className="rounded-lg p-2 text-gray-500 hover:bg-gray-100">
          <ArrowLeft className="h-5 w-5" />
        </button>
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900">{platform.name}</h1>
          <p className="text-sm text-gray-500">
            {platformTypeLabel[platform.platform_type] ?? platform.platform_type} · {platform.host}:{platform.port}
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" onClick={() => testMutation.mutate()} disabled={testMutation.isPending}>
            <Zap className="h-4 w-4" /> 测试连接
          </Button>
          <Button variant="secondary" size="sm" onClick={() => syncMutation.mutate()} disabled={syncMutation.isPending}>
            <RefreshCw className={cn('h-4 w-4', syncMutation.isPending && 'animate-spin')} /> 同步
          </Button>
        </div>
      </div>

      {/* Test result */}
      {testMutation.data && (
        <div className={cn('flex items-center gap-2 rounded-lg px-4 py-2 text-sm', testMutation.data.success ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700')}>
          <Info className="h-4 w-4" />
          {testMutation.data.message ?? (testMutation.data.success ? '连接成功' : '连接失败')}
          {testMutation.data.latency_ms != null && <span className="text-gray-500">({testMutation.data.latency_ms}ms)</span>}
        </div>
      )}

      {/* Platform info */}
      <div className="grid grid-cols-3 gap-4">
        <Card className="flex items-center gap-3">
          <div className="rounded-xl bg-blue-50 p-3"><Server className="h-5 w-5 text-blue-600" /></div>
          <div>
            <p className="text-xs text-gray-500">平台类型</p>
            <p className="text-sm font-semibold">{platformTypeLabel[platform.platform_type] ?? platform.platform_type}</p>
          </div>
        </Card>
        <Card className="flex items-center gap-3">
          <div className="rounded-xl bg-green-50 p-3"><MapPin className="h-5 w-5 text-green-600" /></div>
          <div>
            <p className="text-xs text-gray-500">连接地址</p>
            <p className="text-sm font-semibold">{platform.host}:{platform.port}</p>
          </div>
        </Card>
        <Card className="flex items-center gap-3">
          <div className="rounded-xl bg-purple-50 p-3"><Calendar className="h-5 w-5 text-purple-600" /></div>
          <div>
            <p className="text-xs text-gray-500">上次同步</p>
            <p className="text-sm font-semibold">{platform.last_sync_at ?? '从未'}</p>
          </div>
        </Card>
      </div>

      {/* Tabs + Search + Table */}
      <div className="space-y-4">
        <div className="flex items-center gap-4">
          <div className="flex gap-1 rounded-lg bg-gray-100 p-1">
            {(Object.keys(TAB_CONFIG) as TabKey[]).map((key) => {
              const cfg = TAB_CONFIG[key]
              const Icon = cfg.icon
              return (
                <button
                  key={key}
                  onClick={() => handleTabChange(key)}
                  className={cn('flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                    activeTab === key ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {cfg.label}
                </button>
              )
            })}
          </div>
          <div className="relative flex-1 max-w-xs">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <Input
              placeholder={`搜索${TAB_CONFIG[activeTab].label}...`}
              value={searchQuery}
              onChange={(e) => { setSearchQuery(e.target.value); setPage(1) }}
              className="pl-9"
            />
          </div>
          <span className="text-sm text-gray-500">共 {resourceData?.total ?? 0} 条</span>
        </div>

        <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
          <Table columns={columns} data={resourceData?.items ?? []} rowKey={(r) => String(r.id)} loading={resourceLoading} />
          {totalPages > 1 && (
            <Pagination page={page} pages={totalPages} total={resourceData?.total ?? 0} pageSize={PAGE_SIZE} onPageChange={setPage} />
          )}
        </div>
      </div>
    </div>
  )
}

// ─── Column definitions per tab ───────────────────────────

function getColumns(tab: TabKey): Column<Asset>[] {
  if (tab === 'vms') return vmColumns
  if (tab === 'hosts') return hostColumns
  return datastoreColumns
}

const vmColumns: Column<Asset>[] = [
  {
    key: 'name',
    title: '名称',
    render: (r) => (
      <div>
        <p className="text-sm font-medium text-gray-900">{r.name}</p>
        {r.metadata_?.os_type && <p className="text-xs text-gray-500">{r.metadata_.os_type as string}</p>}
      </div>
    ),
  },
  {
    key: 'status',
    title: '状态',
    render: (r) => <StatusBadge status={r.status} />,
  },
  {
    key: 'cpu',
    title: 'CPU',
    render: (r) => {
      const cores = r.metadata_?.cpu_cores ?? r.cpu
      const usage = r.metadata_?.cpu_usage_mhz
      return (
        <div>
          <span className="text-sm">{cores ?? '-'} 核</span>
          {usage != null && <p className="text-xs text-gray-500">{usage} MHz</p>}
        </div>
      )
    },
  },
  {
    key: 'memory',
    title: '内存',
    render: (r) => {
      const total = r.metadata_?.memory_mb ?? r.memory
      const used = r.metadata_?.mem_usage_mb
      const pct = r.metadata_?.mem_usage_pct
      return (
        <div>
          <span className="text-sm">{formatMB(total)}</span>
          {used != null && <p className="text-xs text-gray-500">{used} MB ({pct ?? '-'}%)</p>}
        </div>
      )
    },
  },
  {
    key: 'disk_usage',
    title: '磁盘使用',
    render: (r) => {
      const used = r.metadata_?.disk_used_gb
      const count = r.metadata_?.disk_count
      return (
        <div>
          {used != null ? <span className="text-sm">{used} GB</span> : <span className="text-sm">-</span>}
          {count != null && <p className="text-xs text-gray-500">{count} 块磁盘</p>}
        </div>
      )
    },
  },
  {
    key: 'ip',
    title: 'IP 地址',
    render: (r) => <span className="font-mono text-sm">{r.ip_address || '-'}</span>,
  },
  {
    key: 'host',
    title: '所在主机',
    render: (r) => <span className="text-xs text-gray-600">{(r.metadata_?.host as string) || r.host_name || '-'}</span>,
  },
  {
    key: 'uptime',
    title: '运行时间',
    render: (r) => {
      const sec = r.metadata_?.uptime_seconds as number | undefined
      if (!sec) return <span className="text-xs text-gray-400">-</span>
      const days = Math.floor(sec / 86400)
      const hours = Math.floor((sec % 86400) / 3600)
      return <span className="text-xs text-gray-600">{days > 0 ? `${days}天` : ''}{hours}小时</span>
    },
  },
  {
    key: 'datastore',
    title: '存储',
    render: (r) => <span className="text-xs text-gray-600 truncate max-w-[120px] block">{(r.metadata_?.datastore as string) || '-'}</span>,
  },
]

const hostColumns: Column<Asset>[] = [
  {
    key: 'name',
    title: '主机名',
    render: (r) => (
      <div>
        <p className="text-sm font-medium text-gray-900">{r.name}</p>
        {r.metadata_?.esxi_version && <p className="text-xs text-gray-500">{r.metadata_.esxi_version as string}</p>}
      </div>
    ),
  },
  {
    key: 'status',
    title: '状态',
    render: (r) => <StatusBadge status={r.status} />,
  },
  {
    key: 'ip',
    title: 'IP 地址',
    render: (r) => <span className="font-mono text-sm">{r.ip_address || '-'}</span>,
  },
  {
    key: 'cpu',
    title: 'CPU',
    render: (r) => {
      const cores = r.metadata_?.cpu_cores
      const usage = r.metadata_?.cpu_usage_mhz
      return (
        <div>
          <span className="text-sm">{cores ?? '-'} 核</span>
          {usage != null && <p className="text-xs text-gray-500">{usage} MHz</p>}
        </div>
      )
    },
  },
  {
    key: 'memory',
    title: '内存',
    render: (r) => {
      const total = r.metadata_?.memory_mb
      const used = r.metadata_?.mem_usage_mb
      const pct = r.metadata_?.mem_usage_pct
      return (
        <div>
          <span className="text-sm">{formatMB(total)}</span>
          {used != null && <p className="text-xs text-gray-500">{used} MB ({pct ?? '-'}%)</p>}
        </div>
      )
    },
  },
  {
    key: 'vm_count',
    title: '虚拟机数',
    render: (r) => <span className="font-medium">{r.metadata_?.vm_count ?? '-'}</span>,
  },
  {
    key: 'model',
    title: '型号',
    render: (r) => <span className="text-gray-600">{(r.metadata_?.model as string) || '-'}</span>,
  },
]

const datastoreColumns: Column<Asset>[] = [
  {
    key: 'name',
    title: '存储名称',
    render: (r) => <span className="font-medium text-gray-900">{r.name}</span>,
  },
  {
    key: 'status',
    title: '状态',
    render: (r) => <StatusBadge status={r.status} />,
  },
  {
    key: 'type',
    title: '类型',
    render: (r) => <span className="text-gray-600">{(r.metadata_?.type as string) || '-'}</span>,
  },
  {
    key: 'capacity',
    title: '总容量',
    render: (r) => <span>{r.metadata_?.capacity_gb ? `${r.metadata_.capacity_gb} GB` : '-'}</span>,
  },
  {
    key: 'used',
    title: '已使用',
    render: (r) => <span>{r.metadata_?.used_gb ? `${r.metadata_.used_gb} GB` : '-'}</span>,
  },
  {
    key: 'usage',
    title: '使用率',
    render: (r) => {
      const pct = (r.metadata_?.usage_percent as number) ?? 0
      return <UsageBar percent={pct} />
    },
  },
  {
    key: 'url',
    title: '路径',
    render: (r) => <span className="font-mono text-xs text-gray-500 truncate max-w-[200px] block">{(r.metadata_?.url as string) || '-'}</span>,
  },
]
