import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  RefreshCw,
  Plus,
  Zap,
  ArrowRight,
  CheckCircle,
  XCircle,
  Loader2,
  Server,
  HardDrive,
  Clock,
  Monitor,
  Trash2,
} from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Modal } from '@/components/ui/Modal'
import { Input } from '@/components/ui/Input'
import { Tabs } from '@/components/ui/Tabs'
import {
  getPlatforms,
  syncPlatform,
  syncAllPlatforms,
  testPlatformConnection,
  createPlatform,
  deletePlatform,
} from '@/api/platforms'
import type { Platform, PlatformCreateRequest } from '@/api/platforms'
import { cn } from '@/utils/cn'
import { useNavigate } from 'react-router-dom'

// ─── Platform Type Badge Colors ──────────────────────────────

const platformTypeColor: Record<string, 'blue' | 'cyan' | 'green' | 'orange' | 'purple'> = {
  vsphere: 'blue',
  fusioncompute: 'cyan',
  cnware: 'green',
  openstack: 'orange',
  kvm: 'purple',
}

const platformTypeLabel: Record<string, string> = {
  vsphere: 'vSphere',
  fusioncompute: 'FusionCompute',
  cnware: 'CNware',
  openstack: 'OpenStack',
  kvm: 'KVM',
}

const statusColor: Record<string, 'green' | 'red' | 'gray' | 'yellow'> = {
  healthy: 'green',
  warning: 'yellow',
  critical: 'red',
  unknown: 'gray',
}

const statusLabel: Record<string, string> = {
  healthy: '健康',
  warning: '警告',
  critical: '严重',
  unknown: '未知',
}

// ─── Platform Card ───────────────────────────────────────────

function PlatformCard({
  platform,
  onSync,
  onTest,
  onDelete,
  onDetail,
}: {
  platform: Platform
  onSync: (id: number) => void
  onTest: (id: number) => void
  onDelete: (id: number) => void
  onDetail: (id: number) => void
}) {
  // 测试连接 mutation 按 card 各自管理
  const testMutation = useMutation({
    mutationFn: () => testPlatformConnection(platform.id),
  })

  const health = (platform.health_status ?? (platform.connected ? 'healthy' : 'unknown')) as string
  const vmCount = platform.vm_count ?? 0
  const hostCount = platform.host_count ?? 0
  const lastSync = platform.last_sync_at ?? '从未'

  return (
    <Card className="relative">
      {/* 顶栏 */}
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Server className="h-5 w-5 text-gray-400" />
          <button
            onClick={() => onDetail(platform.id)}
            className="text-sm font-semibold text-gray-900 hover:text-primary-600"
          >
            {platform.name}
          </button>
        </div>
        <Badge variant={platformTypeColor[platform.platform_type] ?? 'gray'}>
          {platformTypeLabel[platform.platform_type] ?? platform.platform_type}
        </Badge>
      </div>

      {/* 状态行 */}
      <div className="mb-3 flex items-center gap-2">
        <Badge variant={statusColor[health] ?? 'gray'}>{statusLabel[health] ?? health}</Badge>
        <span className="text-xs text-gray-400">
          {platform.host}:{platform.port}
        </span>
      </div>

      {/* 指标 */}
      <div className="mb-4 grid grid-cols-3 gap-2 rounded-lg bg-gray-50 p-3">
        <div className="text-center">
          <p className="text-lg font-semibold text-gray-900">{vmCount}</p>
          <p className="text-xs text-gray-500">VMs</p>
        </div>
        <div className="text-center">
          <p className="text-lg font-semibold text-gray-900">{hostCount}</p>
          <p className="text-xs text-gray-500">主机</p>
        </div>
        <div className="text-center">
          <div className="flex items-center justify-center gap-1 text-xs text-gray-500">
            <Clock className="h-3 w-3" />
            <span>{lastSync}</span>
          </div>
          <p className="mt-0.5 text-xs text-gray-400">上次同步</p>
        </div>
      </div>

      {/* 操作按钮 */}
      <div className="flex flex-wrap gap-2">
        <Button
          size="sm"
          variant="ghost"
          onClick={() => onSync(platform.id)}
          title="同步"
        >
          <RefreshCw className="h-3.5 w-3.5" />
        </Button>
        <Button
          size="sm"
          variant="ghost"
          onClick={() => testMutation.mutate()}
          disabled={testMutation.isPending}
          title="测试连接"
        >
          {testMutation.isPending ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
          ) : (
            <Zap className="h-3.5 w-3.5" />
          )}
        </Button>
        <Button
          size="sm"
          variant="ghost"
          onClick={() => onDetail(platform.id)}
          title="详情"
        >
          <ArrowRight className="h-3.5 w-3.5" />
        </Button>
        <Button
          size="sm"
          variant="ghost"
          onClick={() => onDelete(platform.id)}
          title="删除"
        >
          <Trash2 className="h-3.5 w-3.5 text-red-500" />
        </Button>
      </div>

      {/* 测试结果反馈条 */}
      {testMutation.data && (
        <div
          className={cn(
            'mt-3 flex items-center gap-2 rounded-lg px-3 py-2 text-xs',
            testMutation.data.success ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700',
          )}
        >
          {testMutation.data.success ? (
            <CheckCircle className="h-4 w-4" />
          ) : (
            <XCircle className="h-4 w-4" />
          )}
          {testMutation.data.message ?? (testMutation.data.success ? '连接成功' : '连接失败')}
          {testMutation.data.latency_ms != null && (
            <span className="text-gray-500">({testMutation.data.latency_ms}ms)</span>
          )}
        </div>
      )}
    </Card>
  )
}

// ─── Register Platform Modal ──────────────────────────────────

const platformTypeOptions: Array<{ value: string; label: string; icon: React.ComponentType<any> }> = [
  { value: 'vsphere', label: 'VMware vSphere', icon: Server },
  { value: 'fusioncompute', label: '华为 FusionCompute', icon: Monitor },
  { value: 'cnware', label: 'CNware', icon: HardDrive },
  { value: 'openstack', label: 'OpenStack', icon: Server },
  { value: 'kvm', label: 'KVM', icon: Monitor },
  { value: 'kubernetes', label: 'Kubernetes', icon: Server },
]

/** 表单验证错误 */
interface FormErrors {
  name?: string
  host?: string
  port?: string
  username?: string
}

function validateForm(form: PlatformCreateRequest): FormErrors {
  const errors: FormErrors = {}
  if (!form.name.trim()) {
    errors.name = '请输入平台名称'
  } else if (form.name.length > 128) {
    errors.name = '名称不能超过 128 个字符'
  }
  if (!form.host.trim()) {
    errors.host = '请输入主机地址'
  } else if (!/^[a-zA-Z0-9._\-:]+$/.test(form.host)) {
    errors.host = '地址格式不正确'
  }
  if (form.port < 0 || form.port > 65535) {
    errors.port = '端口范围 0-65535'
  }
  if (!form.username.trim()) {
    errors.username = '请输入用户名'
  }
  return errors
}

function RegisterModal({
  open,
  onClose,
}: {
  open: boolean
  onClose: () => void
}) {
  const [step, setStep] = useState<1 | 2>(1)
  const [selectedType, setSelectedType] = useState<string>('')
  const [form, setForm] = useState<PlatformCreateRequest>({
    name: '',
    platform_type: '',
    host: '',
    port: 443,
    username: '',
    password: '',
  })
  const [errors, setErrors] = useState<FormErrors>({})
  const [submitted, setSubmitted] = useState(false)
  const queryClient = useQueryClient()

  const createMutation = useMutation({
    mutationFn: createPlatform,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['platforms'] })
      handleClose()
    },
  })

  const handleSelectType = (type: string) => {
    setSelectedType(type)
    setForm((prev) => ({ ...prev, platform_type: type }))
    setStep(2)
  }

  const handleSubmit = () => {
    setSubmitted(true)
    const validationErrors = validateForm(form)
    setErrors(validationErrors)
    if (Object.keys(validationErrors).length === 0) {
      createMutation.mutate(form)
    }
  }

  const handleClose = () => {
    onClose()
    setStep(1)
    setSelectedType('')
    setErrors({})
    setSubmitted(false)
    setForm({ name: '', platform_type: '', host: '', port: 443, username: '', password: '' })
  }

  const updateField = (field: keyof PlatformCreateRequest, value: string | number) => {
    setForm((prev) => ({ ...prev, [field]: value }))
    if (submitted) {
      const newForm = { ...form, [field]: value }
      setErrors(validateForm(newForm))
    }
  }

  return (
    <Modal isOpen={open} onClose={handleClose} title="注册平台" size="lg">
      {step === 1 && (
        <div>
          <p className="mb-4 text-sm text-gray-500">选择平台类型</p>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {platformTypeOptions.map((opt) => (
              <button
                key={opt.value}
                onClick={() => handleSelectType(opt.value)}
                className="flex flex-col items-center gap-2 rounded-xl border border-gray-200 p-4 transition-all hover:border-primary-400 hover:bg-primary-50"
              >
                <opt.icon className="h-8 w-8 text-gray-500" />
                <span className="text-xs font-medium text-gray-700">{opt.label}</span>
              </button>
            ))}
          </div>
          <div className="mt-4 flex justify-end">
            <Button variant="ghost" onClick={handleClose}>
              取消
            </Button>
          </div>
        </div>
      )}

      {step === 2 && (
        <div className="space-y-4">
          <div className="flex items-center gap-2 text-sm text-gray-500">
            <Badge variant={platformTypeColor[selectedType] ?? 'gray'}>
              {platformTypeLabel[selectedType] ?? selectedType}
            </Badge>
            <button
              className="text-primary-600 hover:text-primary-700"
              onClick={() => setStep(1)}
            >
              更改类型
            </button>
          </div>

          <div>
            <Input
              label="平台名称 *"
              placeholder="例如：北京机房 vCenter"
              value={form.name}
              onChange={(e) => updateField('name', e.target.value)}
            />
            {errors.name && <p className="mt-1 text-xs text-red-500">{errors.name}</p>}
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Input
                label="主机地址 *"
                placeholder="例如：192.168.1.100"
                value={form.host}
                onChange={(e) => updateField('host', e.target.value)}
              />
              {errors.host && <p className="mt-1 text-xs text-red-500">{errors.host}</p>}
            </div>
            <div>
              <Input
                label="端口"
                type="number"
                value={String(form.port)}
                onChange={(e) => updateField('port', Number(e.target.value))}
              />
              {errors.port && <p className="mt-1 text-xs text-red-500">{errors.port}</p>}
            </div>
          </div>
          <div>
            <Input
              label="用户名 *"
              placeholder="管理员用户名"
              value={form.username}
              onChange={(e) => updateField('username', e.target.value)}
            />
            {errors.username && <p className="mt-1 text-xs text-red-500">{errors.username}</p>}
          </div>
          <Input
            label="密码"
            type="password"
            placeholder="管理员密码"
            value={form.password}
            onChange={(e) => updateField('password', e.target.value)}
          />

          {createMutation.isError && (
            <p className="text-sm text-red-600">
              {createMutation.error?.message ?? '创建失败，请检查输入'}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" onClick={handleClose}>
              取消
            </Button>
            <Button
              variant="secondary"
              onClick={() => setStep(1)}
            >
              上一步
            </Button>
            <Button
              onClick={handleSubmit}
              disabled={createMutation.isPending || !form.name || !form.host || !form.username}
            >
              {createMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              完成注册
            </Button>
          </div>
        </div>
      )}
    </Modal>
  )
}

// ─── Pending Approval / Audit Log (placeholders) ──────────────

function PendingApprovalTab() {
  return (
    <div className="flex h-40 items-center justify-center text-sm text-gray-400">
      暂无待审批平台
    </div>
  )
}

function AuditLogTab() {
  return (
    <div className="flex h-40 items-center justify-center text-sm text-gray-400">
      审计日志功能即将上线
    </div>
  )
}

// ─── Main Page ────────────────────────────────────────────────

export default function PlatformsPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [subTab, setSubTab] = useState('list')
  const [showRegister, setShowRegister] = useState(false)

  const { data, isLoading, error } = useQuery({
    queryKey: ['platforms'],
    queryFn: getPlatforms,
  })

  const syncMutation = useMutation({
    mutationFn: syncPlatform,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['platforms'] }),
  })

  const syncAllMutation = useMutation({
    mutationFn: syncAllPlatforms,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['platforms'] }),
  })

  const deleteMutation = useMutation({
    mutationFn: deletePlatform,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['platforms'] }),
  })

  return (
    <div className="space-y-6">
      {/* 标题 + 操作 */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">平台管理</h1>
          <p className="mt-1 text-sm text-gray-500">
            管理虚拟化平台与容器平台的接入
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            onClick={() => syncAllMutation.mutate()}
            disabled={syncAllMutation.isPending}
          >
            <RefreshCw className={cn('h-4 w-4', syncAllMutation.isPending && 'animate-spin')} />
            同步全部
          </Button>
          <Button onClick={() => setShowRegister(true)}>
            <Plus className="h-4 w-4" />
            注册平台
          </Button>
        </div>
      </div>

      {/* 子标签页 */}
      <Tabs
        tabs={[
          { key: 'list', label: '平台列表' },
          { key: 'pending', label: '待审批' },
          { key: 'audit', label: '审计日志' },
        ]}
        activeKey={subTab}
        onChange={setSubTab}
      />

      {/* 内容区 */}
      {subTab === 'list' && (
        <>
          {isLoading ? (
            <div className="flex h-40 items-center justify-center">
              <Loader2 className="h-6 w-6 animate-spin text-primary-600" />
            </div>
          ) : error ? (
            <div className="flex h-40 items-center justify-center text-red-600">
              {(error as Error)?.message ?? '加载失败'}
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {(data?.items ?? []).map((p) => (
                <PlatformCard
                  key={p.id}
                  platform={p}
                  onSync={(id) => syncMutation.mutate(id)}
                  onTest={() => {}}
                  onDelete={(id) => deleteMutation.mutate(id)}
                  onDetail={(id) => navigate(`/platforms/${id}`)}
                />
              ))}
              {(data?.items ?? []).length === 0 && (
                <div className="col-span-2 flex h-40 items-center justify-center text-sm text-gray-400">
                  暂无平台，点击右上角注册
                </div>
              )}
            </div>
          )}
        </>
      )}

      {subTab === 'pending' && <PendingApprovalTab />}
      {subTab === 'audit' && <AuditLogTab />}

      {/* 注册弹窗 */}
      <RegisterModal open={showRegister} onClose={() => setShowRegister(false)} />
    </div>
  )
}
