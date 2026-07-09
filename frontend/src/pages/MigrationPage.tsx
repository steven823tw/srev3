/** Migration Page — SREv4 migration center UI (design phase) */
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'

export default function MigrationPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">迁移中心</h1>
        <Badge variant="warning">设计中</Badge>
      </div>

      <Card>
        <h2 className="text-lg font-semibold mb-4">迁移场景</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-4 border border-gray-700 rounded">
            <h3 className="font-medium mb-2">同平台迁移</h3>
            <p className="text-sm text-gray-400">vMotion / KVM Live Migration / FusionCompute DRM</p>
          </div>
          <div className="p-4 border border-gray-700 rounded">
            <h3 className="font-medium mb-2">跨平台迁移 (V2V)</h3>
            <p className="text-sm text-gray-400">virt-v2v + qemu-img + 驱动注入</p>
          </div>
          <div className="p-4 border border-gray-700 rounded">
            <h3 className="font-medium mb-2">OVF/OVA 导入导出</h3>
            <p className="text-sm text-gray-400">govc export.ovf / import.ovf</p>
          </div>
          <div className="p-4 border border-gray-700 rounded">
            <h3 className="font-medium mb-2">增量同步</h3>
            <p className="text-sm text-gray-400">CBT / rsync / ZFS send/receive</p>
          </div>
        </div>
      </Card>

      <Card>
        <h2 className="text-lg font-semibold mb-4">设计状态</h2>
        <p className="text-gray-400">
          迁移模块需要真实环境验证，当前处于设计阶段。
          详细设计文档见 <code>docs/SREv4_M6_MIGRATION_DESIGN.md</code>
        </p>
      </Card>
    </div>
  )
}
