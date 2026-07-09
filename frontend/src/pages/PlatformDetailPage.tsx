import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, RefreshCw, Server, Monitor, HardDrive, Search, Loader2, MapPin, Calendar, Zap, GitMerge, Info, Database,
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

const vmStatusBadge: Record<string, 'green' | 'red' | 'gray' | 'yellow'> = {
  running: 'green', stopped: 'gray', error: 'red', suspended: 'yellow',
}
const vmStatusLabel: Record<string, string> = {
  running: '运行中', stopped: '已停止', error: '异常', suspended: '已挂起',
}

const PAGE_SIZE = 20

type TabKey = 'vms' | 'hosts' | 'datastores'

const TAB_CONFIG: Record<TabKey, { label: string; assetType: string; icon: typeof Monitor }> = {
  vms: { label: '虚拟机', assetType: 'vm', icon: Monitor },
  hosts: { label: '宿主机', assetType: 'host', icon: Server },
  datastores: { label: '数据存储', assetType: 'datastore', icon: HardDrive },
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

  const testMutation = useMutation({
    mutationFn: () => testPlatformConnection(platformId),
  })

  if (platformLoading) {
    return <div className="flex h-64 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-primary-600" /></div>
  }
  if (platformError || !platform) {
    return <div className="flex h-64 items-center justify-center text-red-600">{(platformError as Error)?.message ?? '平台不存在'}</div>
  }

  const handleTabChange = (key: string) => {
    setActiveTab(key as TabKey)
    setPage(1)
    setSearchQuery('')
  }

  const columns = getColumns(activeTab)
  const totalPages = Math.ceil((resourceData?.total ?? 0) / PAGE_SIZE)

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

      {/* Platform info cards */}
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
          <Table<Asset>
            columns={columns}
            data={resourceData?.items ?? []}
            rowKey={(row) => String(row.id)}
            loading={resourceLoading}
          />
          {totalPages > 1 && (
            <Pagination
              page={page}
              pages={totalPages}
              total={resourceData?.total ?? 0}
              pageSize={PAGE_SIZE}
              onPageChange={setPage}
            />
          )}
        </div>
      </div>
    </div>
  )
}

function getColumns(tab: TabKey): Column<Asset>[] {
  if (tab === 'vms') {
    return [
      { key: 'name', title: 'VM 名称', render: (row) => <span className="font-medium text-gray-900">{row.name}</span> },
      { key: 'status', title: '状态', render: (row) => <Badge variant={vmStatusBadge[row.status] ?? 'gray'}>{vmStatusLabel[row.status] ?? row.status}</Badge> },
      { key: 'cpu', title: 'CPU', render: (row) => <span>{row.cpu ?? '-'} 核</span> },
      { key: 'memory', title: '内存', render: (row) => <span>{row.memory ?? '-'} GB</span> },
      { key: 'ip_address', title: 'IP 地址', render: (row) => <span className="font-mono">{row.ip_address ?? '-'}</span> },
      { key: 'host_name', title: '宿主机', render: (row) => <span className="text-gray-600">{row.host_name ?? '-'}</span> },
      { key: 'os', title: '操作系统', render: (row) => <span className="text-gray-600">{row.os ?? '-'}</span> },
    ]
  }

  if (tab === 'hosts') {
    return [
      { key: 'name', title: '主机名', render: (row) => <span className="font-medium text-gray-900">{row.name}</span> },
      { key: 'status', title: '状态', render: (row) => <Badge variant={vmStatusBadge[row.status] ?? 'gray'}>{vmStatusLabel[row.status] ?? row.status}</Badge> },
      { key: 'ip_address', title: 'IP 地址', render: (row) => <span className="font-mono">{row.ip_address ?? '-'}</span> },
      { key: 'cpu', title: 'CPU 核数', render: (row) => <span>{row.cpu ?? '-'}</span> },
      { key: 'memory', title: '内存', render: (row) => <span>{row.memory ?? '-'} GB</span> },
      { key: 'os', title: '系统', render: (row) => <span className="text-gray-600">{row.os ?? '-'}</span> },
    ]
  }

  // datastores
  return [
    { key: 'name', title: '存储名称', render: (row) => <span className="font-medium text-gray-900">{row.name}</span> },
    { key: 'status', title: '状态', render: (row) => <Badge variant={vmStatusBadge[row.status] ?? 'gray'}>{vmStatusLabel[row.status] ?? row.status}</Badge> },
    { key: 'ip_address', title: '挂载路径', render: (row) => <span className="font-mono text-xs">{row.ip_address ?? '-'}</span> },
    { key: 'host_name', title: '类型', render: (row) => <span className="text-gray-600">{row.host_name ?? '-'}</span> },
  ]
}
