/** Operations Page — SREv4 atomic operation execution UI */
import { useState } from 'react'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { Input } from '@/components/ui/Input'
import { executeOperation } from '@/api/operations'

export default function OperationsPage() {
  const [result, setResult] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const handleExecute = async () => {
    setLoading(true)
    try {
      const data = await executeOperation('infra.ping', { target: 'localhost' })
      setResult(JSON.stringify(data, null, 2))
    } catch (e: any) {
      setResult(`Error: ${e.message}`)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">运维操作</h1>
        <Badge variant="info">M5 原子操作</Badge>
      </div>

      <Card>
        <h2 className="text-lg font-semibold mb-4">快速操作</h2>
        <div className="grid grid-cols-2 gap-4 mb-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">操作 ID</label>
            <Input value="infra.ping" readOnly />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">目标</label>
            <Input value="localhost" readOnly />
          </div>
        </div>
        <Button onClick={handleExecute} disabled={loading}>
          {loading ? '执行中...' : '执行 Ping'}
        </Button>
        {result && (
          <pre className="mt-4 p-4 bg-gray-900 rounded text-sm text-green-400 overflow-auto">
            {result}
          </pre>
        )}
      </Card>
    </div>
  )
}
