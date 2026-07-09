import { Search, Bell, User, LogOut } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/stores/authStore'

export default function Header() {
  const navigate = useNavigate()
  const { user, logout } = useAuthStore()

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <header className="flex h-14 items-center justify-between border-b border-gray-200 bg-white px-6">
      {/* 搜索栏 */}
      <button
        className="flex w-80 items-center gap-2 rounded-lg border border-gray-200 bg-gray-50 px-3 py-1.5 text-sm text-gray-400 transition-colors hover:border-gray-300 hover:text-gray-500"
        aria-label="搜索"
      >
        <Search className="h-4 w-4" />
        <span>搜索资源、告警、平台...</span>
        <kbd className="ml-auto rounded border border-gray-200 bg-white px-1.5 py-0.5 font-mono text-[10px] text-gray-400">
          ⌘K
        </kbd>
      </button>

      {/* 右侧操作区 */}
      <div className="flex items-center gap-3">
        {/* 通知铃 */}
        <button
          className="relative rounded-lg p-2 text-gray-400 transition-colors hover:bg-gray-100 hover:text-gray-600"
          aria-label="通知"
        >
          <Bell className="h-[18px] w-[18px]" />
          <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-red-500" />
        </button>

        {/* 用户信息 + 登出 */}
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-2 rounded-full py-1 pl-1 pr-3">
            <div className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-pink-500 text-xs font-medium text-white">
              <User className="h-3.5 w-3.5" />
            </div>
            <span className="text-sm font-medium text-gray-700">
              {user?.username ?? '未登录'}
            </span>
          </div>
          <button
            onClick={handleLogout}
            className="rounded-lg p-2 text-gray-400 transition-colors hover:bg-gray-100 hover:text-red-500"
            aria-label="登出"
            title="登出"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  )
}
