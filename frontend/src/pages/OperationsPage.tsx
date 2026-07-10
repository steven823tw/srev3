import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Play, Search, Filter, Clock, CheckCircle, XCircle, Loader2, Zap } from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Table } from '@/components/ui/Table'
import type { Column } from '@/components/ui/Table'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { EmptyState } from '@/components/ui/EmptyState'
import { httpClient } from '@/api/client'

interface OperationDef {
  id: string
  name: string
  description: string
  category: string
  risk_level: string
  params_schema: Record<string, unknown>
}

interface ExecutionRecord {
  operation_id: string
  success: boolean
  duration_ms: number
  error?: string
  timestamp?: string
}

const RISK_COLORS: Record<string, string> = {
  low: 'bg-green-100 text-green-700',
  medium: 'bg-yellow-100 text-yellow-700',
  high: 'bg-orange-100 text-orange-700',
  critical: 'bg-red-100 text-red-700',
}

const CATEGORY_OPTIONS = [
  { value: '', label: '全部分类' },
  { value: 'infra', label: '基础设施' },
  { value: 'compute', label: '计算' },
  { value: 'storage', label: '存储' },
  { value: 'network', label: '网络' },
  { value: 'security', label: '安全' },
  { value: 'database', label: '数据库' },
  { value: 'monitoring', label: '监控' },
]

export default function OperationsPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [selectedOp, setSelectedOp] = useState<OperationDef | null>(null)
  const [paramValues, setParamValues] = useState<Record<string, string>>({})
  const [execResult, setExecResult] = useState<Record<string, unknown> | null>(null)

  // Fetch operation catalog
  const { data: catalog, isLoading } = useQuery({
    queryKey: ['operations', category],
    queryFn: async () => {
      const params = category ? `?category=${category}` : ''
      return httpClient.get<{ items: OperationDef[]; total: number }>(`/operations${params}`)
    },
  })

  // Fetch execution history
  const { data: history } = useQuery({
    queryKey: ['operation-history'],
    queryFn: async () => {
      return httpClient.get<{ items: ExecutionRecord[]; total: number }>('/operations/history/recent')
    },
  })

  // Execute mutation
  const execMutation = useMutation({
    mutationFn: async (body: { operation_id: string; params: Record<string, string> }) => {
      return httpClient.post('/operations/execute', body)
    },
    onSuccess: (data) => {
      setExecResult(data as Record<string, unknown>)
      queryClient.invalidateQueries({ queryKey: ['operation-history'] })
    },
    onError: (err: Error) => {
      setExecResult({ error: err.message })
    },
  })

  const operations = catalog?.items ?? []
  const filtered = operations.filter((op) => {
    if (!search) return true
    const q = search.toLowerCase()
    return op.id.toLowerCase().includes(q) || op.name.toLowerCase().includes(q) || op.description.toLowerCase().includes(q)
  })

  const handleExecute = () => {
    if (!selectedOp) return
    execMutation.mutate({ operation_id: selectedOp.id, params: paramValues })
  }

  const handleSelectOp = (op: OperationDef) => {
    setSelectedOp(op)
    setParamValues({})
    setExecResult(null)
  }

  // Table columns for operation catalog
  const columns: Column<OperationDef>[] = [
    {
      key: 'id',
      title: '操作 ID',
      render: (op) => (
        <button
          onClick={() => handleSelectOp(op)}
          className="text-left font-mono text-sm text-primary-600 hover:text-primary-800 hover:underline"
        >
          {op.id}
        </button>
      ),
    },
    { key: 'name', title: '名称', render: (op) => <span>{op.name}</span> },
    { key: 'category', title: '分类', render: (op) => <span>{op.category}</span> },
    {
      key: 'risk_level',
      title: '风险',
      render: (op) => (
        <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${RISK_COLORS[op.risk_level] ?? 'bg-gray-100 text-gray-600'}`}>
          {op.risk_level}
        </span>
      ),
    },
    {
      key: 'action',
      title: '',
      render: (op) => (
        <Button size="sm" variant="ghost" onClick={() => handleSelectOp(op)}>
          <Play className="h-3.5 w-3.5" />
        </Button>
      ),
    },
  ]

  // Table columns for history
  const historyColumns: Column<ExecutionRecord>[] = [
    { key: 'operation_id', title: '操作', render: (r) => <span>{r.operation_id}</span> },
    {
      key: 'success',
      title: '结果',
      render: (r) =>
        r.success ? (
          <span className="flex items-center gap-1 text-green-600"><CheckCircle className="h-4 w-4" /> 成功</span>
        ) : (
          <span className="flex items-center gap-1 text-red-600"><XCircle className="h-4 w-4" /> 失败</span>
        ),
    },
    {
      key: 'duration_ms',
      title: '耗时',
      render: (r) => (r.duration_ms != null ? `${r.duration_ms}ms` : '-'),
    },
    {
      key: 'error',
      title: '错误',
      render: (r) => (r.error ? <span className="text-sm text-red-500 truncate max-w-xs block">{r.error}</span> : '-'),
    },
  ]

  if (isLoading) {
    return <div className="flex h-full items-center justify-center"><LoadingSpinner size="lg" /></div>
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">运维操作</h1>
        <div className="flex items-center gap-2">
          <Badge variant="blue">{operations.length} 个可用操作</Badge>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Operation catalog */}
        <div className="lg:col-span-2 space-y-4">
          {/* Filters */}
          <div className="flex gap-3">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
              <Input
                placeholder="搜索操作..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-9"
              />
            </div>
            <Select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              options={CATEGORY_OPTIONS}
            />
          </div>

          {/* Operations table */}
          {filtered.length === 0 ? (
            <EmptyState icon={<Zap className="h-10 w-10" />} title="没有找到操作" description="尝试调整搜索条件" />
          ) : (
            <Table columns={columns} data={filtered} rowKey={(op) => op.id} />
          )}

          {/* Execution history */}
          <Card>
            <h2 className="mb-4 text-lg font-semibold flex items-center gap-2">
              <Clock className="h-5 w-5 text-gray-400" /> 执行历史
            </h2>
            {(history?.items?.length ?? 0) === 0 ? (
              <p className="text-sm text-gray-500">暂无执行记录</p>
            ) : (
              <Table columns={historyColumns} data={history?.items ?? []} rowKey={(_, i) => String(i)} />
            )}
          </Card>
        </div>

        {/* Right: Execute panel */}
        <div className="space-y-4">
          <Card>
            <h2 className="mb-4 text-lg font-semibold flex items-center gap-2">
              <Play className="h-5 w-5 text-primary-600" /> 执行操作
            </h2>

            {selectedOp ? (
              <div className="space-y-4">
                <div>
                  <p className="text-sm font-medium text-gray-900">{selectedOp.name}</p>
                  <p className="text-xs text-gray-500 mt-1">{selectedOp.description}</p>
                  <div className="flex gap-2 mt-2">
                    <span className="text-xs text-gray-400 font-mono">{selectedOp.id}</span>
                    <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${RISK_COLORS[selectedOp.risk_level] ?? 'bg-gray-100 text-gray-600'}`}>
                      {selectedOp.risk_level}
                    </span>
                  </div>
                </div>

                {/* Dynamic params */}
                {selectedOp.params_schema?.properties && Object.entries(selectedOp.params_schema.properties as Record<string, { type?: string; description?: string; default?: unknown }>).map(([key, schema]) => (
                  <div key={key}>
                    <label className="block text-sm text-gray-600 mb-1">
                      {schema.description ?? key}
                      {(selectedOp.params_schema.required as string[])?.includes(key) && (
                        <span className="text-red-500 ml-0.5">*</span>
                      )}
                    </label>
                    <Input
                      placeholder={String(schema.default ?? key)}
                      value={paramValues[key] ?? ''}
                      onChange={(e) => setParamValues((prev) => ({ ...prev, [key]: e.target.value }))}
                    />
                  </div>
                ))}

                <Button onClick={handleExecute} disabled={execMutation.isPending} className="w-full">
                  {execMutation.isPending ? (
                    <><Loader2 className="h-4 w-4 animate-spin mr-2" /> 执行中...</>
                  ) : (
                    <><Play className="h-4 w-4 mr-2" /> 执行</>
                  )}
                </Button>
              </div>
            ) : (
              <p className="text-sm text-gray-500">← 从左侧选择一个操作</p>
            )}
          </Card>

          {/* Result */}
          {execResult && (
            <Card>
              <h3 className="mb-2 text-sm font-semibold text-gray-700">执行结果</h3>
              {execResult.error ? (
                <div className="rounded-lg bg-red-50 border border-red-200 p-3">
                  <p className="text-sm text-red-700">{String(execResult.error)}</p>
                </div>
              ) : (
                <pre className="p-3 bg-gray-900 rounded-lg text-xs text-green-400 overflow-auto max-h-64">
                  {JSON.stringify(execResult, null, 2)}
                </pre>
              )}
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
