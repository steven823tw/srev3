import { cn } from '@/utils/cn'
import { ChevronDown } from 'lucide-react'
import { useState } from 'react'

interface Option {
  label: string
  value: string
}

interface SelectProps {
  options: Option[]
  value?: string
  onChange: (value: string) => void
  placeholder?: string
  className?: string
  disabled?: boolean
}

// Select 组件
export function Select({
  options, value, onChange, placeholder = '请选择...', className, disabled = false,
}: SelectProps) {
  const [open, setOpen] = useState(false)
  const selected = options.find((o) => o.value === value)

  return (
    <div className={cn('relative', className)}>
      <button
        type="button"
        disabled={disabled}
        onClick={() => setOpen(!open)}
        className={cn(
          'flex w-full items-center justify-between rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm',
          'transition-colors focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500',
          disabled && 'cursor-not-allowed bg-gray-50 opacity-60',
          !value && 'text-gray-400',
        )}
      >
        <span className={value ? 'text-gray-700' : 'text-gray-400'}>
          {selected?.label ?? placeholder}
        </span>
        <ChevronDown className={cn('h-4 w-4 text-gray-400 transition-transform', open && 'rotate-180')} />
      </button>
      {open && (
        <>
          <div className="fixed inset-0 z-10" onClick={() => setOpen(false)} />
          <div className="absolute z-20 mt-1 max-h-60 w-full overflow-y-auto rounded-lg border border-gray-200 bg-white shadow-lg">
            {options.map((option) => (
              <button
                key={option.value}
                type="button"
                className={cn(
                  'block w-full px-3 py-2 text-left text-sm transition-colors hover:bg-gray-50',
                  option.value === value && 'bg-primary-50 text-primary-700',
                )}
                onClick={() => { onChange(option.value); setOpen(false) }}
              >{option.label}</button>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

export default Select
