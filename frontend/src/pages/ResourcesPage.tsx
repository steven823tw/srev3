import { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Server, HardDrive, Database, Monitor, Search, RefreshCw, CheckCircle, XCircle, AlertTriangle, Loader2 } from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Table } from '@/components/ui/Table'
import type { Column } from '@/components/ui/Table'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { httpClient } from '@/api/client'

interface Resource {
  id: number
  name: string
  asset_type: string
  platform: string
  status: string
  ip_address: string | null
  hostname: string | null
  tags: Record<string, unknown> | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

interface ResourceStats {
  total_resources: number
  by_type: Array<{ asset_type: string; count: number }>
  by_status: Array<{ status: string; count: number }>
  by_platform: Array<{ platform: string; count: number }>
}

interface PaginatedResponse {
  items: Resource[]
  total: number
  page: number
  page_size: number
}

const TYPE_CONFIG: Record<string, { label: string; icon: typeof Server; color: string }> = {
  vm: { label: '虚拟机', icon: Monitor, color: 'text-blue-600 bg-blue-50' },
  host: { label: '主机', icon: Server, color: 'text-green-600 bg-green-50' },
  cluster: { label: '集群', icon: Database, color: 'text-purple-600 bg-purple-50' },
  datastore: { label: '存储', icon: HardDrive, color: 'text-orange-600 bg-orange-50' },
}

const STATUS_CONFIG: Record<string, { label: string; variant: 'green' | 'red' | 'gray' | 'yellow' }> = {
  running: { label: '运行中', variant: 'green' },
  stopped: { label: '已停止', variant: 'red' },
  error: { label: '错误', variant: 'red' },
  normal: { label: '正常', variant: 'green' },
  unknown: { label: '未知', variant: 'gray' },
}

export default function ResourcesPage() {
  const [activeType, setActiveType] = useState<string>('all')
  const [search, setSearch] = useState('')

  // Fetch stats
  const { data: stats } = useQuery({
    queryKey: ['resource-stats'],
    queryFn: async () => httpClient.get<ResourceStats>('/resources/stats'),
  })

  // Fetch all resources
  const { data, isLoading, refetch, isFetching } = useQuery({
    queryKey: ['resources'],
    queryFn: async () => httpClient.get<PaginatedResponse>('/resources'),
  })

  const resources = data?.items ?? []

  // Filter by type and search
  const filtered = useMemo(() => {
    let items = resources
    if (activeType !== 'all') {
      items = items.filter((r) => r.asset_type === activeType)
    }
    if (search) {
      const q = search.toLowerCase()
      items = items.filter(
        (r) =>
          r.name.toLowerCase().includes(q) ||
          (r.ip_address ?? '').toLowerCase().includes(q) ||
          (r.hostname ?? '').toLowerCase().includes(q),
      )
    }
    return items
  }, [resources, activeType, search])

  // Type counts
  const typeCounts = useMemo(() => {
    const map: Record<string, number> = {}
    for (const t of stats?.by_type ?? []) {
      map[t.asset_type] = t.count
    }
    return map
  }, [stats])

  const statusCounts = useMemo(() => {
    const map: Record<string, number> = {}
    for (const s of stats?.by_status ?? []) {
      map[s.status] = s.count
    }
    return map
  }, [stats])

  if (isLoading) {
    return <div className="flex h-full items-center justify-center"><LoadingSpinner size="lg" /></div>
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
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
        <Card className="text-center">
          <p className="text-2xl font-bold text-gray-900">{stats?.total_resources ?? 0}</p>
          <p className="text-sm text-gray-500">总资源</p>
        </Card>
        {['vm', 'host', 'cluster', 'datastore'].map((type) => {
          const cfg = TYPE_CONFIG[type]
          const Icon = cfg.icon
          return (
            <Card key={type} className="text-center">
              <div className="flex items-center justify-center gap-1 mb-1">
                <Icon className={`h-4 w-4 ${cfg.color.split(' ')[0]}`} />
              </div>
              <p className="text-2xl font-bold text-gray-900">{typeCounts[type] ?? 0}</p>
              <p className="text-sm text-gray-500">{cfg.label}</p>
            </Card>
          )
        })}
      </div>

      {/* Type tabs + search */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex gap-1 rounded-lg bg-gray-100 p-1">
          <button
            onClick={() => setActiveType('all')}
            className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
              activeType === 'all' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            全部 ({resources.length})
          </button>
          {['vm', 'host', 'cluster', 'datastore'].map((type) => {
            const cfg = TYPE_CONFIG[type]
            return (
              <button
                key={type}
                onClick={() => setActiveType(type)}
                className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                  activeType === type ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                {cfg.label} ({typeCounts[type] ?? 0})
              </button>
            )
          })}
        </div>
        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <Input
            placeholder="搜索名称、IP..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9"
          />
        </div>
      </div>

      {/* Resource table */}
      {filtered.length === 0 ? (
        <EmptyState
          icon={<Database className="h-10 w-10" />}
          title="没有找到资源"
          description={search ? '尝试调整搜索条件' : '同步平台后资源会自动导入'}
        />
      ) : (
        <ResourceTable resources={filtered} />
      )}
    </div>
  )
}

function ResourceTable({ resources }: { resources: Resource[] }) {
  const firstType = resources[0]?.asset_type ?? 'vm'

  const columns: Column<Resource>[] = [
    {
      key: 'name',
      title: '名称',
      render: (_, r) => {
        const cfg = TYPE_CONFIG[r.asset_type] ?? TYPE_CONFIG.vm
        const Icon = cfg.icon
        return (
          <div className="flex items-center gap-2">
            <div className={`flex h-8 w-8 items-center justify-center rounded-lg ${cfg.color}`}>
              <Icon className="h-4 w-4" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-900">{r.name}</p>
              <p className="text-xs text-gray-500">{r.hostname ?? '-'}</p>
            </div>
          </div>
        )
      },
    },
    {
      key: 'status',
      title: '状态',
      render: (_, r) => {
        const cfg = STATUS_CONFIG[r.status] ?? STATUS_CONFIG.unknown
        return <Badge variant={cfg.variant}>{cfg.label}</Badge>
      },
    },
    {
      key: 'ip_address',
      title: 'IP 地址',
      render: (_, r) => (
        <span className="font-mono text-sm">{r.ip_address || '-'}</span>
      ),
    },
    // Type-specific columns
    ...(firstType === 'vm'
      ? [
          {
            key: 'vm_details',
            title: '配置',
            render: (_: unknown, r: Resource) => {
              const meta = r.metadata_ ?? {}
              const nics = meta.nic_count ?? 0
              const mac = meta.mac_address ?? ''
              return (
                <div className="text-xs text-gray-600">
                  <p>NIC: {nics}</p>
                  {mac && <p className="font-mono text-gray-400">{mac}</p>}
                </div>
              )
            },
          } as Column<Resource>,
        ]
      : []),
    ...(firstType === 'datastore'
      ? [
          {
            key: 'capacity',
            title: '容量',
            render: (_: unknown, r: Resource) => {
              const meta = r.metadata_ ?? {}
              const cap = meta.capacity_gb ?? 0
              const used = meta.used_gb ?? 0
              const pct = meta.usage_percent ?? 0
              return (
                <div className="min-w-[120px]">
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-gray-600">{used} / {cap} GB</span>
                    <span className={pct > 80 ? 'text-red-600 font-medium' : 'text-gray-500'}>{pct}%</span>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-gray-200">
                    <div
                      className={`h-1.5 rounded-full transition-all ${pct > 80 ? 'bg-red-500' : pct > 60 ? 'bg-yellow-500' : 'bg-green-500'}`}
                      style={{ width: `${Math.min(pct, 100)}%` }}
                    />
                  </div>
                </div>
              )
            },
          } as Column<Resource>,
        ]
      : []),
    {
      key: 'platform',
      title: '平台',
      render: (_, r) => <span className="text-sm text-gray-600">{r.platform}</span>,
    },
    {
      key: 'created_at',
      title: '导入时间',
      render: (_, r) => (
        <span className="text-xs text-gray-500">
          {r.created_at ? new Date(r.created_at).toLocaleDateString('zh-CN') : '-'}
        </span>
      ),
    },
  ]

  return <Table columns={columns} data={resources} rowKey={(r) => r.id} />
}
