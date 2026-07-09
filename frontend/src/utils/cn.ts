import { clsx } from 'clsx'
import type { ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

// clsx + tailwind-merge 工具函数，用于智能合并 className
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}
