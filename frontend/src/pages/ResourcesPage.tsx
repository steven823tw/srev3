import { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  Search,
  Download,
  Play,
  Square,
  GitMerge,
  Trash2,
  Loader2,
} from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Pagination } from '@/components/ui/Pagination'
import { Select } from '@/components/ui/Select'
import { getResources, getResourceStats } from '@/api/resources'
import type { Asset } from '@/api/resources'
import { cn } from '@/utils/cn'

// ─── Platform Color Dot ───────────────────────────────────────

const platformColorMap: Record<string, string> = {
  vsphere: 'bg-blue-500',
  fusioncompute: 'bg-cyan-500',
  cnware: 'bg-green-500',
  openstack: 'bg-orange-500',
  kvm: 'bg-purple-500',
}

function PlatformDot({ platform }: { platform: string }) {
  return (
    <span
      className={cn(
        'inline-block h-2.5 w-2.5 rounded-full',
        platformColorMap[platform?.toLowerCase()] ?? 'bg-gray-400',
      )}
    />
  )
}

// ─── Status Badge ──────────────────────────────────────────────

const statusColor: Record<string, 'green' | 'red' | 'gray' | 'yellow'> = {
  running: 'green',
  online: 'green',
  stopped: 'gray',
  offline: 'gray',
  error: 'red',
  warning: 'yellow',
  suspended: 'yellow',
}

const statusLabel: Record<string, string> = {
  running: '运行中',
  online: '在线',
  stopped: '已停止',
  offline: '离线',
  error: '异常',
  warning: '警告',
  suspended: '已挂起',
}

// ─── Main Page ────────────────────────────────────────────────

export default function ResourcesPage() {
  const [search, setSearch] = useState('')
  const [platformFilter, setPlatformFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<Set<number>>(new Set())
  const pageSize = 20

  // 统计查询
  const { data: stats } = useQuery({
    queryKey: ['resource-stats'],
    queryFn: getResourceStats,
  })

  // 资源列表查询
  const { data, isLoading, error } = useQuery({
    queryKey: ['resources', page, pageSize, search, platformFilter, typeFilter, statusFilter],
    queryFn: () =>
      getResources({
        search: search || undefined,
        platform_id: platformFilter || undefined,
        type: typeFilter || undefined,
        status: statusFilter || undefined,
        page,
        pageSize,
      }),
  })

  // 全选 / 单选
  const allSelected = useMemo(() => {
    const items = data?.items ?? []
    return items.length > 0 && items.every((item) => selected.has(item.id))
  }, [data?.items, selected])

  const toggleAll = () => {
    const items = data?.items ?? []
    const next = new Set(selected)
    if (allSelected) {
      items.forEach((item) => next.delete(item.id))
    } else {
      items.forEach((item) => next.add(item.id))
    }
    setSelected(next)
  }

  const toggleOne = (id: number) => {
    const next = new Set(selected)
    if (next.has(id)) {
      next.delete(id)
    } else {
      next.add(id)
    }
    setSelected(next)
  }

  // 导出 CSV
  const exportCSV = () => {
    const items = data?.items ?? []
    if (items.length === 0) return
    const header = ['名称', '类型', '平台', '状态', 'CPU', '内存', 'IP', '宿主机']
    const rows = items.map((item) => [
      item.name,
      item.asset_type,
      item.platform,
      item.status,
      String(item.cpu ?? ''),
      String(item.memory ?? ''),
      item.ip_address ?? '',
      item.host_name ?? '',
    ])
    const csv = [header, ...rows].map((r) => r.join(',')).join('\n')
    const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `resources-${new Date().toISOString().slice(0, 10)}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  const clearSelection = () => setSelected(new Set())

  return (
    <div className="space-y-6">
      {/* 标题 */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">资源总览</h1>
          <p className="mt-1 text-sm text-gray-500">
            查看和管理所有平台的虚拟资源
          </p>
        </div>
        <Button variant="secondary" onClick={exportCSV}>
          <Download className="h-4 w-4" />
          导出 CSV
        </Button>
      </div>

      {/* 统计卡片 */}
      {stats && (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <Card className="text-center">
            <p className="text-2xl font-bold text-gray-900">{stats.total_resources}</p>
            <p className="text-sm text-gray-500">总资源数</p>
          </Card>
          <Card className="text-center">
            <p className="text-2xl font-bold text-blue-600">
              {stats.by_platform?.find((p) => p.platform === 'vsphere')?.count ?? 0}
            </p>
            <p className="text-sm text-gray-500">vSphere</p>
          </Card>
          <Card className="text-center">
            <p className="text-2xl font-bold text-green-600">
              {stats.by_platform?.find((p) => p.platform === 'cnware')?.count ?? 0}
            </p>
            <p className="text-sm text-gray-500">CNware</p>
          </Card>
          <Card className="text-center">
            <p className="text-2xl font-bold text-orange-600">
              {stats.by_platform?.find((p) => p.platform === 'openstack')?.count ?? 0}
            </p>
            <p className="text-sm text-gray-500">OpenStack</p>
          </Card>
        </div>
      )}

      {/* 过滤条 */}
      <Card>
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex-1">
            <Input
              placeholder="搜索名称、IP、主机名…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
            />
          </div>
          <div className="w-40">
            <Select
              placeholder="全部平台"
              value={platformFilter}
              onChange={(v) => {
                setPlatformFilter(v)
                setPage(1)
              }}
              options={[
                { label: 'vSphere', value: 'vsphere' },
                { label: 'FusionCompute', value: 'fusioncompute' },
                { label: 'CNware', value: 'cnware' },
                { label: 'OpenStack', value: 'openstack' },
                { label: 'KVM', value: 'kvm' },
              ]}
            />
          </div>
          <div className="w-32">
            <Select
              placeholder="全部类型"
              value={typeFilter}
              onChange={(v) => {
                setTypeFilter(v)
                setPage(1)
              }}
              options={[
                { label: 'VM', value: 'vm' },
                { label: '主机', value: 'host' },
                { label: '存储', value: 'datastore' },
              ]}
            />
          </div>
          <div className="w-32">
            <Select
              placeholder="全部状态"
              value={statusFilter}
              onChange={(v) => {
                setStatusFilter(v)
                setPage(1)
              }}
              options={[
                { label: '运行中', value: 'running' },
                { label: '已停止', value: 'stopped' },
                { label: '异常', value: 'error' },
                { label: '警告', value: 'warning' },
              ]}
            />
          </div>
        </div>
      </Card>

      {/* 批量操作栏 */}
      {selected.size > 0 && (
        <div className="flex items-center gap-3 rounded-xl border border-primary-200 bg-primary-50 px-4 py-3">
          <span className="text-sm font-medium text-primary-700">
            已选择 {selected.size} 项
          </span>
          <div className="flex gap-2">
            <Button size="sm" variant="secondary">
              <Play className="h-3.5 w-3.5" />
              启动
            </Button>
            <Button size="sm" variant="secondary">
              <Square className="h-3.5 w-3.5" />
              停止
            </Button>
            <Button size="sm" variant="secondary">
              <GitMerge className="h-3.5 w-3.5" />
              迁移
            </Button>
            <Button size="sm" variant="danger" onClick={clearSelection}>
              <Trash2 className="h-3.5 w-3.5" />
              删除
            </Button>
          </div>
          <button
            className="ml-auto text-sm text-primary-700 hover:text-primary-800"
            onClick={clearSelection}
          >
            取消选择
          </button>
        </div>
      )}

      {/* 资源表格 */}
      {isLoading ? (
        <div className="flex h-40 items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-primary-600" />
        </div>
      ) : error ? (
        <div className="flex h-40 items-center justify-center text-red-600">
          {(error as Error)?.message ?? '加载失败'}
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-gray-200 bg-white">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-gray-200 bg-gray-50">
                  <th className="px-4 py-3 w-10">
                    <input
                      type="checkbox"
                      checked={allSelected}
                      onChange={toggleAll}
                      className="h-4 w-4 rounded border-gray-300 accent-primary-600"
                    />
                  </th>
                  <th className="px-4 py-3 font-medium text-gray-600">名称</th>
                  <th className="px-4 py-3 font-medium text-gray-600">类型</th>
                  <th className="px-4 py-3 font-medium text-gray-600">平台</th>
                  <th className="px-4 py-3 font-medium text-gray-600">状态</th>
                  <th className="px-4 py-3 font-medium text-gray-600">CPU</th>
                  <th className="px-4 py-3 font-medium text-gray-600">内存</th>
                  <th className="px-4 py-3 font-medium text-gray-600">IP 地址</th>
                  <th className="px-4 py-3 font-medium text-gray-600">宿主机</th>
                </tr>
              </thead>
              <tbody>
                {(data?.items ?? []).map((item) => (
                  <tr
                    key={item.id}
                    className={cn(
                      'border-b border-gray-100 transition-colors hover:bg-gray-50',
                      selected.has(item.id) && 'bg-primary-50',
                    )}
                  >
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={selected.has(item.id)}
                        onChange={() => toggleOne(item.id)}
                        className="h-4 w-4 rounded border-gray-300 accent-primary-600"
                      />
                    </td>
                    <td className="px-4 py-3 font-medium text-gray-900">{item.name}</td>
                    <td className="px-4 py-3 text-gray-700 capitalize">{item.asset_type}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <PlatformDot platform={item.platform} />
                        <span className="text-gray-700">{item.platform}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={statusColor[item.status] ?? 'gray'}>
                        {statusLabel[item.status] ?? item.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-gray-700">{item.cpu ?? '-'} 核</td>
                    <td className="px-4 py-3 text-gray-700">{item.memory ?? '-'} GB</td>
                    <td className="px-4 py-3 text-gray-700">{item.ip_address ?? '-'}</td>
                    <td className="px-4 py-3 text-gray-700">{item.host_name ?? '-'}</td>
                  </tr>
                ))}
                {(data?.items ?? []).length === 0 && (
                  <tr>
                    <td colSpan={9} className="px-4 py-12 text-center text-gray-400">
                      暂无资源数据
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* 分页 */}
          <div className="border-t border-gray-200">
            <Pagination
              page={page}
              pages={Math.ceil((data?.total ?? 0) / pageSize)}
              total={data?.total ?? 0}
              pageSize={pageSize}
              onPageChange={setPage}
            />
          </div>
        </div>
      )}
    </div>
  )
}
