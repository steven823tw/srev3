import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  RefreshCw,
  Server,
  Monitor,
  HardDrive,
  Search,
  Loader2,
  MapPin,
  Calendar,
  Zap,
  GitMerge,
  Info,
} from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Tabs } from '@/components/ui/Tabs'
import { Pagination } from '@/components/ui/Pagination'
import { Table } from '@/components/ui/Table'
import type { Column } from '@/components/ui/Table'
import { getPlatform, syncPlatform, testPlatformConnection } from '@/api/platforms'
import { getResources } from '@/api/resources'
import { cn } from '@/utils/cn'
import type { Asset } from '@/api/resources'

// ─── Constants ────────────────────────────────────────────────

const vmStatusBadge: Record<string, 'green' | 'red' | 'gray' | 'yellow'> = {
  running: 'green',
  stopped: 'gray',
  error: 'red',
  suspended: 'yellow',
}

const vmStatusLabel: Record<string, string> = {
  running: '运行中',
  stopped: '已停止',
  error: '异常',
  suspended: '已挂起',
}

const platformTypeLabel: Record<string, string> = {
  vsphere: 'VMware vSphere',
  fusioncompute: '华为 FusionCompute',
  cnware: 'CNware',
  openstack: 'OpenStack',
  kvm: 'KVM',
}

// ─── VM Table Column Definitions ──────────────────────────────

const vmColumns: Column<Asset>[] = [
  {
    key: 'name',
    title: 'VM 名称',
    render: (row) => (
      <span className="font-medium text-gray-900">{row.name}</span>
    ),
  },
  {
    key: 'status',
    title: '状态',
    render: (row) => (
      <Badge variant={vmStatusBadge[row.status] ?? 'gray'}>
        {vmStatusLabel[row.status] ?? row.status}
      </Badge>
    ),
  },
  {
    key: 'cpu',
    title: 'CPU',
    render: (row) => <span className="text-gray-700">{row.cpu ?? '-'} 核</span>,
  },
  {
    key: 'memory',
    title: '内存',
    render: (row) => <span className="text-gray-700">{row.memory ?? '-'} GB</span>,
  },
  {
    key: 'ip_address',
    title: 'IP 地址',
    render: (row) => <span className="text-gray-700">{row.ip_address ?? '-'}</span>,
  },
  {
    key: 'host_name',
    title: '宿主机',
    render: (row) => <span className="text-gray-700">{row.host_name ?? '-'}</span>,
  },
  {
    key: 'os',
    title: '操作系统',
    render: (row) => <span className="text-gray-700">{row.os ?? '-'}</span>,
  },
]

// ─── Main Page ────────────────────────────────────────────────

export default function PlatformDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const platformId = Number(id)

  const [activeTab, setActiveTab] = useState<'vms' | 'hosts' | 'datastores'>('vms')
  const [searchQuery, setSearchQuery] = useState('')
  const [page, setPage] = useState(1)
  const pageSize = 20

  // 平台详情查询
  const {
    data: platform,
    isLoading: platformLoading,
    error: platformError,
  } = useQuery({
    queryKey: ['platform', platformId],
    queryFn: () => getPlatform(platformId),
    enabled: !!platformId,
  })

  // 资源列表查询
  const {
    data: resourceData,
    isLoading: resourceLoading,
  } = useQuery({
    queryKey: ['platform-resources', platformId, activeTab, page, pageSize, searchQuery],
    queryFn: () =>
      getResources({
        platform_id: String(platformId),
        type: activeTab === 'vms' ? 'vm' : activeTab === 'hosts' ? 'host' : 'datastore',
        search: searchQuery,
        page,
        pageSize,
      }),
    enabled: !!platformId,
  })

  // 同步 / 测试 mutation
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
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-primary-600" />
      </div>
    )
  }

  if (platformError || !platform) {
    return (
      <div className="flex h-64 items-center justify-center text-red-600">
        {(platformError as Error)?.message ?? '平台不存在'}
      </div>
    )
  }

  const health = (platform.health_status ?? (platform.connected ? 'healthy' : 'unknown')) as string

  return (
    <div className="space-y-6">
      {/* 顶部导航 */}
      <div className="flex items-center gap-3">
        <button
          onClick={() => navigate('/platforms')}
          className="rounded-lg p-2 text-gray-500 transition-colors hover:bg-gray-100"
        >
          <ArrowLeft className="h-5 w-5" />
        </button>
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900">{platform.name}</h1>
          <p className="text-sm text-gray-500">
            {platformTypeLabel[platform.platform_type] ?? platform.platform_type} · {platform.host}:{platform.port}
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => testMutation.mutate()}
            disabled={testMutation.isPending}
          >
            <Zap className="h-4 w-4" />
            测试连接
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => syncMutation.mutate()}
            disabled={syncMutation.isPending}
          >
            <RefreshCw className={cn('h-4 w-4', syncMutation.isPending && 'animate-spin')} />
            同步
          </Button>
          <Button
            size="sm"
            onClick={() => navigate('/migration')}
          >
            <GitMerge className="h-4 w-4" />
            迁移
          </Button>
        </div>
      </div>

      {/* 测试连接反馈 */}
      {testMutation.data && (
        <div
          className={cn(
            'flex items-center gap-2 rounded-lg px-4 py-2 text-sm',
            testMutation.data.success ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700',
          )}
        >
          <Info className="h-4 w-4" />
          {testMutation.data.message ?? (testMutation.data.success ? '连接成功' : '连接失败')}
          {testMutation.data.latency_ms != null && (
            <span className="text-gray-500">({testMutation.data.latency_ms}ms)</span>
          )}
        </div>
      )}

      {/* 平台信息卡 */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Card className="flex items-center gap-3">
          <div className="rounded-xl bg-blue-50 p-3 text-blue-600">
            <Server className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs text-gray-500">平台类型</p>
            <p className="text-sm font-semibold text-gray-900">
              {platformTypeLabel[platform.platform_type] ?? platform.platform_type}
            </p>
          </div>
        </Card>
        <Card className="flex items-center gap-3">
          <div className="rounded-xl bg-green-50 p-3 text-green-600">
            <MapPin className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs text-gray-500">连接地址</p>
            <p className="text-sm font-semibold text-gray-900">
              {platform.host}:{platform.port}
            </p>
          </div>
        </Card>
        <Card className="flex items-center gap-3">
          <div className="rounded-xl bg-yellow-50 p-3 text-yellow-600">
            <Calendar className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs text-gray-500">上次同步</p>
            <p className="text-sm font-semibold text-gray-900">
              {platform.last_sync_at ?? '从未'}
            </p>
          </div>
        </Card>
      </div>

      {/* 设备统计 */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Card className="flex items-center gap-4">
          <div className="rounded-full bg-blue-100 p-3">
            <Monitor className="h-6 w-6 text-blue-600" />
          </div>
          <div>
            <p className="text-2xl font-bold text-gray-900">{platform.vm_count ?? 0}</p>
            <p className="text-sm text-gray-500">虚拟机</p>
          </div>
        </Card>
        <Card className="flex items-center gap-4">
          <div className="rounded-full bg-green-100 p-3">
            <Server className="h-6 w-6 text-green-600" />
          </div>
          <div>
            <p className="text-2xl font-bold text-gray-900">{platform.host_count ?? 0}</p>
            <p className="text-sm text-gray-500">宿主机</p>
          </div>
        </Card>
        <Card className="flex items-center gap-4">
          <div className="rounded-full bg-purple-100 p-3">
            <HardDrive className="h-6 w-6 text-purple-600" />
          </div>
          <div>
            <p className="text-2xl font-bold text-gray-900">—</p>
            <p className="text-sm text-gray-500">数据存储</p>
          </div>
        </Card>
      </div>

      {/* 标签页 + 搜索/过滤 */}
      <div className="space-y-4">
        <Tabs
          tabs={[
            { key: 'vms', label: '虚拟机' },
            { key: 'hosts', label: '宿主机' },
            { key: 'datastores', label: '数据存储' },
          ]}
          activeKey={activeTab}
          onChange={(key) => {
            setActiveTab(key as typeof activeTab)
            setPage(1)
          }}
        />

        {/* 搜索过滤条 */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex-1">
            <Input
              placeholder="搜索名称、IP、主机名…"
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value)
                setPage(1)
              }}
            />
          </div>
        </div>

        {/* VM 表格 */}
        {activeTab === 'vms' && (
          <>
            <Table<Asset>
              columns={vmColumns}
              data={resourceData?.items ?? []}
              rowKey={(row) => String(row.id)}
              loading={resourceLoading}
            />
            <Pagination
              page={page}
              pages={Math.ceil((resourceData?.total ?? 0) / pageSize)}
              total={resourceData?.total ?? 0}
              pageSize={pageSize}
              onPageChange={setPage}
            />
          </>
        )}

        {activeTab === 'hosts' && (
          <div className="flex h-40 items-center justify-center text-sm text-gray-400">
            宿主机列表开发中…
          </div>
        )}

        {activeTab === 'datastores' && (
          <div className="flex h-40 items-center justify-center text-sm text-gray-400">
            数据存储列表开发中…
          </div>
        )}
      </div>
    </div>
  )
}
