import { useState, useEffect, useRef } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Server, HardDrive, Database, Monitor, Search, RefreshCw, Loader2 } from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Table } from '@/components/ui/Table'
import type { Column } from '@/components/ui/Table'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { Pagination } from '@/components/ui/Pagination'
import { httpClient } from '@/api/client'

interface Resource {
  id: number
  name: string
  asset_type: string
  platform: string
  status: string
  ip_address: string | null
  hostname: string | null
  metadata_: Record<string, unknown> | null
  created_at: string
}

interface ResourceStats {
  total_resources: number
  by_type: Array<{ asset_type: string; count: number }>
  by_status: Array<{ status: string; count: number }>
}

interface PaginatedResponse {
  items: Resource[]
  total: number
  page: number
  page_size: number
  pages: number
}

const TYPE_TABS = [
  { key: 'all', label: '全部', icon: Database },
  { key: 'vm', label: '虚拟机', icon: Monitor },
  { key: 'host', label: '宿主机', icon: Server },
  { key: 'datastore', label: '存储空间', icon: HardDrive },
  { key: 'cluster', label: '集群', icon: Database },
] as const

const STATUS_COLORS: Record<string, string> = {
  running: 'bg-green-100 text-green-700',
  stopped: 'bg-red-100 text-red-700',
  error: 'bg-red-100 text-red-700',
  normal: 'bg-green-100 text-green-700',
  unknown: 'bg-gray-100 text-gray-600',
}
const STATUS_LABELS: Record<string, string> = {
  running: '运行中', stopped: '已停止', error: '错误', normal: '正常', unknown: '未知',
}

const PAGE_SIZE = 20

export default function ResourcesPage() {
  const [activeType, setActiveType] = useState<string>('all')
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const queryClient = useQueryClient()
  const syncDone = useRef(false)

  // Auto-sync all platforms on first load for real-time data
  useEffect(() => {
    if (syncDone.current) return
    syncDone.current = true
    httpClient.post('/platforms/sync-all').catch(() => {}).finally(() => {
      queryClient.invalidateQueries({ queryKey: ['resources'] })
      queryClient.invalidateQueries({ queryKey: ['resource-stats'] })
    })
  }, [])

  // Stats
  const { data: stats } = useQuery({
    queryKey: ['resource-stats'],
    queryFn: async () => httpClient.get<ResourceStats>('/resources/stats'),
  })

  // Paginated resources by type
  const { data, isLoading, refetch, isFetching, error } = useQuery({
    queryKey: ['resources', activeType, page, search],
    queryFn: async () => {
      const params: Record<string, string | number> = { page, page_size: PAGE_SIZE }
      if (activeType !== 'all') params.asset_type = activeType
      if (search) params.search = search
      return httpClient.get<PaginatedResponse>('/resources', { params })
    },
  })

  const typeCounts: Record<string, number> = {}
  for (const t of stats?.by_type ?? []) typeCounts[t.asset_type] = t.count

  const handleTypeChange = (type: string) => {
    setActiveType(type)
    setPage(1)
  }

  if (isLoading) return <div className="flex h-full items-center justify-center"><LoadingSpinner size="lg" /></div>

  if (error) {
    return (
      <div className="flex h-full items-center justify-center text-red-600">
        加载失败: {(error as Error)?.message ?? '未知错误'}
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">资源管理</h1>
        <Button variant="secondary" onClick={() => refetch()} disabled={isFetching}>
          <RefreshCw className={`h-4 w-4 ${isFetching ? 'animate-spin' : ''}`} />
          刷新
        </Button>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-5 gap-4">
        {TYPE_TABS.map((tab) => {
          const count = tab.key === 'all' ? (stats?.total_resources ?? 0) : (typeCounts[tab.key] ?? 0)
          const Icon = tab.icon
          return (
            <Card
              key={tab.key}
              className={`cursor-pointer text-center transition-all ${activeType === tab.key ? 'ring-2 ring-primary-500 bg-primary-50' : 'hover:shadow-md'}`}
              onClick={() => handleTypeChange(tab.key)}
            >
              <Icon className={`h-5 w-5 mx-auto mb-1 ${activeType === tab.key ? 'text-primary-600' : 'text-gray-400'}`} />
              <p className="text-2xl font-bold text-gray-900">{count}</p>
              <p className="text-sm text-gray-500">{tab.label}</p>
            </Card>
          )
        })}
      </div>

      {/* Search */}
      <div className="flex items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <Input
            placeholder="搜索名称、IP..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            className="pl-9"
          />
        </div>
        <span className="text-sm text-gray-500">
          共 {data?.total ?? 0} 条
          {isFetching && <Loader2 className="inline h-3 w-3 ml-1 animate-spin text-gray-400" />}
        </span>
      </div>

      {/* Table */}
      {(!data?.items?.length) ? (
        <EmptyState
          icon={<Database className="h-10 w-10" />}
          title="没有找到资源"
          description={search ? '尝试调整搜索条件' : '同步平台后资源会自动导入'}
        />
      ) : (
        <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
          <ResourceTable resources={data.items} type={activeType} />
          {data.pages > 1 && (
            <Pagination
              page={data.page}
              pages={data.pages}
              total={data.total}
              pageSize={data.page_size}
              onPageChange={setPage}
            />
          )}
        </div>
      )}
    </div>
  )
}

function ResourceTable({ resources, type }: { resources: Resource[]; type: string }) {
  const columns = getColumns(type)
  return <Table columns={columns} data={resources} rowKey={(r) => r.id} />
}

function getColumns(type: string): Column<Resource>[] {
  const base: Column<Resource>[] = [
    {
      key: 'name',
      title: '名称',
      render: (_, r) => (
        <div>
          <p className="text-sm font-medium text-gray-900">{r.name}</p>
          {r.hostname && r.hostname !== r.name && (
            <p className="text-xs text-gray-500">{r.hostname}</p>
          )}
        </div>
      ),
    },
    {
      key: 'status',
      title: '状态',
      render: (_, r) => {
        const color = STATUS_COLORS[r.status] ?? STATUS_COLORS.unknown
        const label = STATUS_LABELS[r.status] ?? r.status
        return <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium ${color}`}>{label}</span>
      },
    },
  ]

  if (type === 'vm' || type === 'all') {
    base.push({
      key: 'ip_address',
      title: 'IP 地址',
      render: (_, r) => <span className="font-mono text-sm">{r.ip_address || '-'}</span>,
    })
  }

  if (type === 'vm') {
    base.push(
      {
        key: 'cpu',
        title: 'CPU',
        render: (_, r) => <span className="text-sm">{r.metadata_?.cpu_cores ?? '-'} 核</span>,
      },
      {
        key: 'memory',
        title: '内存',
        render: (_, r) => {
          const mb = r.metadata_?.memory_mb as number | undefined
          return <span className="text-sm">{mb ? `${(mb / 1024).toFixed(0)} GB` : '-'}</span>
        },
      },
      {
        key: 'os',
        title: '操作系统',
        render: (_, r) => <span className="text-xs text-gray-600">{r.metadata_?.os_type as string || '-'}</span>,
      },
      {
        key: 'host_name',
        title: '所在主机',
        render: (_, r) => <span className="text-xs text-gray-600">{r.metadata_?.host as string || '-'}</span>,
      },
      {
        key: 'disk',
        title: '磁盘',
        render: (_, r) => <span>{r.metadata_?.disk_count ?? '-'} 块</span>,
      },
      {
        key: 'mac',
        title: 'MAC',
        render: (_, r) => <span className="font-mono text-xs text-gray-500">{(r.metadata_?.mac_address as string) || '-'}</span>,
      },
    )
  }

  if (type === 'host') {
    base.push(
      {
        key: 'ip_address',
        title: 'IP 地址',
        render: (_, r) => <span className="font-mono text-sm">{r.ip_address || '-'}</span>,
      },
      {
        key: 'cpu',
        title: 'CPU',
        render: (_, r) => {
          const cores = r.metadata_?.cpu_cores
          const pct = r.metadata_?.cpu_usage_pct
          return (
            <div>
              <span className="text-sm">{cores ?? '-'} 核</span>
              {pct != null && <p className="text-xs text-gray-500">使用率 {pct}%</p>}
            </div>
          )
        },
      },
      {
        key: 'memory',
        title: '内存',
        render: (_, r) => {
          const total = r.metadata_?.memory_mb as number | undefined
          const used = r.metadata_?.mem_used_mb as number | undefined
          const pct = r.metadata_?.mem_usage_pct
          return (
            <div>
              <span className="text-sm">{total ? `${(total / 1024).toFixed(0)} GB` : '-'}</span>
              {used != null && <p className="text-xs text-gray-500">{(used / 1024).toFixed(0)} GB ({pct ?? '-'}%)</p>}
            </div>
          )
        },
      },
      {
        key: 'vm_count',
        title: '虚拟机数',
        render: (_, r) => <span className="text-sm font-medium">{r.metadata_?.vm_count ?? '-'}</span>,
      },
      {
        key: 'esxi',
        title: '版本',
        render: (_, r) => <span className="text-xs text-gray-600">{r.metadata_?.esxi_version as string || '-'}</span>,
      },
      {
        key: 'model',
        title: '型号',
        render: (_, r) => <span className="text-xs text-gray-600">{(r.metadata_?.model as string) || '-'}</span>,
      },
    )
  }

  if (type === 'datastore') {
    base.push(
      {
        key: 'type',
        title: '类型',
        render: (_, r) => <span className="text-gray-600">{(r.metadata_?.type as string) || '-'}</span>,
      },
      {
        key: 'capacity',
        title: '总容量',
        render: (_, r) => <span className="text-sm">{r.metadata_?.capacity_gb ? `${r.metadata_.capacity_gb} GB` : '-'}</span>,
      },
      {
        key: 'used',
        title: '已使用',
        render: (_, r) => <span className="text-sm">{r.metadata_?.used_gb ? `${r.metadata_.used_gb} GB` : '-'}</span>,
      },
      {
        key: 'usage',
        title: '使用率',
        render: (_, r) => {
          const pct = (r.metadata_?.usage_percent as number) ?? 0
          return (
            <div className="min-w-[100px]">
              <div className="flex justify-between text-xs mb-1">
                <span className={pct > 80 ? 'text-red-600 font-medium' : 'text-gray-600'}>{pct}%</span>
              </div>
              <div className="h-1.5 w-full rounded-full bg-gray-200">
                <div
                  className={`h-1.5 rounded-full ${pct > 80 ? 'bg-red-500' : pct > 60 ? 'bg-yellow-500' : 'bg-green-500'}`}
                  style={{ width: `${Math.min(pct, 100)}%` }}
                />
              </div>
            </div>
          )
        },
      },
    )
  }

  if (type === 'cluster') {
    base.push(
      {
        key: 'ip_address',
        title: 'IP 地址',
        render: (_, r) => <span className="font-mono text-sm">{r.ip_address || '-'}</span>,
      },
    )
  }

  // Platform column for 'all' view
  if (type === 'all') {
    base.push({
      key: 'asset_type',
      title: '类型',
      render: (_, r) => {
        const labels: Record<string, string> = { vm: '虚拟机', host: '宿主机', datastore: '存储', cluster: '集群' }
        return <Badge variant="gray">{labels[r.asset_type] ?? r.asset_type}</Badge>
      },
    })
  }

  base.push({
    key: 'platform',
    title: '平台',
    render: (_, r) => <span className="text-sm text-gray-600">{r.platform}</span>,
  })

  return base
}
