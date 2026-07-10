/** SREv4 全局类型定义 */

// ==================== 通用 API 响应 ====================
export interface ApiResponse<T = unknown> {
  code: number
  message: string
  data: T
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
}

// ==================== 平台 ====================
export type PlatformType = 'vsphere' | 'kvm' | 'fusionsphere' | 'openstack' | 'kubernetes'

export type PlatformStatus = 'online' | 'offline' | 'error' | 'maintenance'

export interface Platform {
  id: string
  name: string
  type: PlatformType
  endpoint: string
  username: string
  status: PlatformStatus
  description?: string
  assetCount: number
  cpuCores: number
  memoryGb: number
  storageGb: number
  createdAt: string
  updatedAt: string
}

// ==================== 资产 ====================
export type AssetType = 'vm' | 'host' | 'datastore' | 'network'

export interface Asset {
  id: string
  platformId: string
  name: string
  type: AssetType
  status: 'online' | 'offline' | 'error'
  metadata: Record<string, unknown>
  createdAt: string
}

// ==================== 归一化资产模型 ====================
export interface NormalizedVM {
  id: string
  platformId: string
  platformType: PlatformType
  name: string
  status: 'running' | 'stopped' | 'suspended'
  cpu: number
  memoryMb: number
  diskGb: number
  ipAddress?: string
  osType?: string
  hostId?: string
  tags: string[]
  createdAt: string
}

export interface NormalizedHost {
  id: string
  platformId: string
  platformType: PlatformType
  name: string
  ipAddress: string
  status: 'online' | 'offline' | 'maintenance'
  cpuSockets: number
  cpuCores: number
  memoryGb: number
  vmCount: number
  tags: string[]
}

export interface NormalizedDatastore {
  id: string
  platformId: string
  platformType: PlatformType
  name: string
  type: string
  capacityGb: number
  freeGb: number
  utilizationPercent: number
}

// ==================== 巡检 ====================
export interface CheckUnit {
  id: string
  name: string
  category: string
  platform: string
  target_type: string
  collector_type: string
  analyzer_type: string
  risk_level: string
  remediation_type: string | null
  default_interval_min: number
  priority: number
  timeout_sec: number
  enabled: boolean
  tags: string[] | null
  description: string | null
}

export interface InspectionRun {
  id: string
  trigger: string
  platform: string | null
  status: string
  total_checks: number
  passed: number
  warnings: number
  criticals: number
  errors: number
  tickets_created: number
  health_score: number | null
  started_at: string | null
  finished_at: string | null
  created_at: string
}

export interface CheckResult {
  id: string
  run_id: string
  check_unit_id: string
  target_type: string | null
  target_id: string | null
  target_name: string | null
  raw_value: Record<string, unknown> | null
  parsed_value: number | null
  status: 'pass' | 'warning' | 'critical' | 'error' | 'skipped'
  reason: string | null
  threshold_warn: number | null
  threshold_crit: number | null
  skipped: boolean
  skip_reason: string | null
  ticket_id: string | null
  duration_ms: number | null
  created_at: string
}

export interface HealthScore {
  total_score: number
  grade: string
  platforms: Record<string, {
    score: number
    grade: string
    total: number
    passed: number
    warnings: number
    criticals: number
    errors: number
  }>
  total_checks: number
  passed: number
  warnings: number
  criticals: number
  errors: number
  last_run_at: string | null
}

export interface InspectionRunRequest {
  platform?: string
  check_unit_ids?: string[]
}

// ==================== 工单 ====================
export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed'
export type TicketPriority = 'low' | 'medium' | 'high' | 'urgent'

export interface Ticket {
  id: string
  title: string
  description: string
  status: TicketStatus
  priority: TicketPriority
  assigneeId?: string
  assigneeName?: string
  createdBy: string
  createdAt: string
  updatedAt: string
  resolvedAt?: string
}

// ==================== 告警 ====================
export type AlertLevel = 'critical' | 'warning' | 'info'
export type AlertStatus = 'active' | 'acknowledged' | 'resolved'

export interface Alert {
  id: string
  title: string
  description: string
  level: AlertLevel
  status: AlertStatus
  platformId?: string
  platformName?: string
  resourceId?: string
  resourceName?: string
  ruleName: string
  triggeredAt: string
  resolvedAt?: string
  acknowledgedAt?: string
  acknowledgedBy?: string
}

// ==================== 用户与权限 ====================
export interface Role {
  id: string
  name: string
  description: string
  permissions: Permission[]
}

export interface Permission {
  id: string
  resource: string
  action: string
  description: string
}

export interface User {
  id: string
  username: string
  email: string
  displayName: string
  avatar?: string
  roleId: string
  roleName: string
  permissions: string[]
  createdAt: string
}

export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  accessToken: string
  refreshToken: string
  expiresIn: number
  user: User
}

// ==================== 迁移 ====================
export type MigrationStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface Migration {
  id: string
  name: string
  sourcePlatform: PlatformType
  sourceVmId: string
  sourceVmName: string
  targetPlatform: PlatformType
  status: MigrationStatus
  progress: number
  startedAt?: string
  completedAt?: string
  errorMessage?: string
  createdAt: string
}

// ==================== 运维操作 ====================
export type OperationStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface Operation {
  id: string
  name: string
  description: string
  platformId: string
  platformType: PlatformType
  assetType: AssetType
  assetId: string
  assetName: string
  status: OperationStatus
  triggeredBy: string
  startedAt?: string
  completedAt?: string
  errorMessage?: string
  steps: OperationStep[]
  createdAt: string
}

export interface OperationStep {
  id: string
  name: string
  status: OperationStatus
  order: number
  startedAt?: string
  completedAt?: string
  errorMessage?: string
}
