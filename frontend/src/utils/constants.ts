/**
 * 全局常量与配置——平台类型、状态标签、颜色映射
 */

import {
  LayoutDashboard,
  Server,
  ClipboardCheck,
  Database,
  Zap,
  ArrowRightLeft,
  Bell,
  Settings,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

// ==================== 平台类型 ====================
export const PlatformTypeEnum = {
  VSPHERE: 'vsphere',
  KVM: 'kvm',
  FUSIONSPHERE: 'fusionsphere',
  OPENSTACK: 'openstack',
  KUBERNETES: 'kubernetes',
} as const

export type PlatformType = (typeof PlatformTypeEnum)[keyof typeof PlatformTypeEnum]

export const PLATFORM_LABELS: Record<PlatformType, string> = {
  vsphere: 'VMware vSphere',
  kvm: 'KVM',
  fusionsphere: '华为 FusionSphere',
  openstack: 'OpenStack',
  kubernetes: 'Kubernetes',
}

export const PLATFORM_ICONS: Record<PlatformType, LucideIcon> = {
  vsphere: Server,
  kvm: Server,
  fusionsphere: Database,
  openstack: Database,
  kubernetes: Settings,
}

export const PLATFORM_COLORS: Record<PlatformType, string> = {
  vsphere: 'bg-blue-500',
  kvm: 'bg-green-500',
  fusionsphere: 'bg-orange-500',
  openstack: 'bg-purple-500',
  kubernetes: 'bg-cyan-500',
}

// ==================== 巡检状态 ====================
export const INSPECTION_STATUS = {
  PENDING: 'pending',
  RUNNING: 'running',
  COMPLETED: 'completed',
  FAILED: 'failed',
} as const

export const INSPECTION_STATUS_LABELS: Record<string, string> = {
  pending: '等待中',
  running: '运行中',
  completed: '已完成',
  failed: '失败',
}

// ==================== 操作状态 ====================
export const OPERATION_STATUS = {
  PENDING: 'pending',
  RUNNING: 'running',
  COMPLETED: 'completed',
  FAILED: 'failed',
  CANCELLED: 'cancelled',
} as const

export const OPERATION_STATUS_LABELS: Record<string, string> = {
  pending: '待审批',
  running: '执行中',
  completed: '已完成',
  failed: '失败',
  cancelled: '已取消',
}

// ==================== 告警严重级别 ====================
export type Severity = 'P0' | 'P1' | 'P2' | 'P3' | 'P4'

export const SEVERITY_CONFIG: Record<Severity, { bg: string; text: string; border: string }> = {
  P0: { bg: 'bg-red-100', text: 'text-red-700', border: 'border-red-300' },
  P1: { bg: 'bg-orange-100', text: 'text-orange-700', border: 'border-orange-300' },
  P2: { bg: 'bg-yellow-100', text: 'text-yellow-700', border: 'border-yellow-300' },
  P3: { bg: 'bg-blue-100', text: 'text-blue-700', border: 'border-blue-300' },
  P4: { bg: 'bg-gray-100', text: 'text-gray-600', border: 'border-gray-300' },
}

// ==================== 告警级别 ====================
export const ALERT_LEVELS = {
  CRITICAL: 'critical',
  WARNING: 'warning',
  INFO: 'info',
} as const

export const ALERT_LEVEL_LABELS: Record<string, string> = {
  critical: '严重',
  warning: '警告',
  info: '提示',
}

// ==================== 导航配置 ====================
export interface NavItem {
  path: string
  label: string
  icon: LucideIcon
}

export const NAV_ITEMS: NavItem[] = [
  { path: '/dashboard', label: '仪表盘', icon: LayoutDashboard },
  { path: '/platforms', label: '平台管理', icon: Server },
  { path: '/inspection', label: '巡检中心', icon: ClipboardCheck },
  { path: '/resources', label: '资源管理', icon: Database },
  { path: '/operations', label: '运维操作', icon: Zap },
  { path: '/migration', label: '迁移管理', icon: ArrowRightLeft },
  { path: '/alerts', label: '告警中心', icon: Bell },
  { path: '/admin', label: '系统管理', icon: Settings },
]

// ==================== 通用状态标签 ====================
export const STATUS_LABELS: Record<string, string> = {
  online: '在线',
  healthy: '健康',
  active: '未处理',
  running: '执行中',
  offline: '离线',
  warning: '告警',
  error: '错误',
  critical: '严重',
  completed: '已完成',
  failed: '失败',
  pending: '待审批',
  acknowledged: '已确认',
  resolved: '已解决',
  cancelled: '已取消',
}

// ==================== 图表颜色 ====================
export const CHART_COLORS = [
  '#3b82f6',
  '#10b981',
  '#f59e0b',
  '#8b5cf6',
  '#ef4444',
  '#06b6d4',
  '#ec4899',
  '#6366f1',
] as const
