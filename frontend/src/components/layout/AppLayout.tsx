import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import Header from './Header'
import { ToastContainer } from '@/components/ui/Toast'
import { useUIStore } from '@/stores/uiStore'

// AppLayout：主布局容器，包含侧边栏 + 顶部栏 + 主内容区 + Toast 容器
export default function AppLayout() {
  const sidebarCollapsed = useUIStore((s) => s.sidebarCollapsed)

  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <Header />
        <main
          className="flex-1 overflow-auto p-6"
          style={{ marginLeft: 0 }}
        >
          <Outlet />
        </main>
      </div>
      <ToastContainer />
    </div>
  )
}
