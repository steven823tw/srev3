import { cn } from '@/utils/cn'
import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight } from 'lucide-react'

interface Props {
  page: number
  pages: number
  total: number
  pageSize: number
  onPageChange: (page: number) => void
}

// Pagination 组件
export function Pagination({ page, pages, total, pageSize, onPageChange }: Props) {
  const start = total === 0 ? 0 : (page - 1) * pageSize + 1
  const end = Math.min(page * pageSize, total)

  const getPageNumbers = (): number[] => {
    if (pages <= 7) return Array.from({ length: pages }, (_, i) => i + 1)
    const nums: number[] = [1]
    const left = Math.max(2, page - 2)
    const right = Math.min(pages - 1, page + 2)
    if (left > 2) nums.push(-1)
    for (let i = left; i <= right; i++) nums.push(i)
    if (right < pages - 1) nums.push(-1)
    nums.push(pages)
    return nums
  }

  if (total === 0) {
    return (
      <div className="flex items-center justify-between px-4 py-3 text-sm text-gray-500">
        <span>共 0 条</span>
      </div>
    )
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
      <span className="text-sm text-gray-500">显示 {start}-{end}，共 {total} 条</span>
      <div className="flex items-center gap-1">
        <button
          className={cn('rounded-lg p-1.5 text-gray-500 transition-colors hover:bg-gray-100', page <= 1 && 'cursor-not-allowed opacity-30')}
          disabled={page <= 1} onClick={() => onPageChange(1)} aria-label="首页"
        >
          <ChevronsLeft className="h-4 w-4" />
        </button>
        <button
          className={cn('rounded-lg p-1.5 text-gray-500 transition-colors hover:bg-gray-100', page <= 1 && 'cursor-not-allowed opacity-30')}
          disabled={page <= 1} onClick={() => onPageChange(page - 1)} aria-label="上一页"
        >
          <ChevronLeft className="h-4 w-4" />
        </button>
        {getPageNumbers().map((p, idx) =>
          p === -1 ? (
            <span key={`e-${idx}`} className="px-1 text-gray-400">…</span>
          ) : (
            <button
              key={p}
              className={cn(
                'min-w-[32px] rounded-lg px-2 py-1 text-sm transition-colors',
                p === page ? 'bg-primary-600 font-medium text-white' : 'text-gray-700 hover:bg-gray-100',
              )}
              onClick={() => onPageChange(p)}
            >{p}</button>
          ),
        )}
        <button
          className={cn('rounded-lg p-1.5 text-gray-500 transition-colors hover:bg-gray-100', page >= pages && 'cursor-not-allowed opacity-30')}
          disabled={page >= pages} onClick={() => onPageChange(page + 1)} aria-label="下一页"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
        <button
          className={cn('rounded-lg p-1.5 text-gray-500 transition-colors hover:bg-gray-100', page >= pages && 'cursor-not-allowed opacity-30')}
          disabled={page >= pages} onClick={() => onPageChange(pages)} aria-label="末页"
        >
          <ChevronsRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  )
}

export default Pagination
