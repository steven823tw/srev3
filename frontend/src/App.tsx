import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from '@/components/layout/AppLayout'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { ErrorBoundary } from '@/components/ui/ErrorBoundary'
import { useAuthStore } from '@/stores/authStore'

// 懒加载页面组件
const LoginPage = lazy(() => import('@/pages/LoginPage'))
const DashboardPage = lazy(() => import('@/pages/DashboardPage'))
const PlatformsPage = lazy(() => import('@/pages/PlatformsPage'))
const PlatformDetailPage = lazy(() => import('@/pages/PlatformDetailPage'))
const InspectionPage = lazy(() => import('@/pages/InspectionPage'))
const InspectionHistoryPage = lazy(() => import('@/pages/InspectionHistoryPage'))
const ResourcesPage = lazy(() => import('@/pages/ResourcesPage'))
const OperationsPage = lazy(() => import('@/pages/OperationsPage'))
const MigrationPage = lazy(() => import('@/pages/MigrationPage'))
const AlertsPage = lazy(() => import('@/pages/AlertsPage'))
const AdminPage = lazy(() => import('@/pages/AdminPage'))
const NotFoundPage = lazy(() => import('@/pages/NotFoundPage'))

// 懒加载 fallback
function PageLoader() {
  return (
    <div className="flex h-full items-center justify-center">
      <LoadingSpinner size="lg" />
    </div>
  )
}

// 页面包装器：ErrorBoundary + Suspense
function Page({ children }: { children: React.ReactNode }) {
  return (
    <ErrorBoundary>
      <Suspense fallback={<PageLoader />}>
        {children}
      </Suspense>
    </ErrorBoundary>
  )
}

// 受保护路由：未登录时跳转到登录页
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}

// 路由配置
export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Page><LoginPage /></Page>} />
      <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Page><DashboardPage /></Page>} />
        <Route path="/platforms" element={<Page><PlatformsPage /></Page>} />
        <Route path="/platforms/:id" element={<Page><PlatformDetailPage /></Page>} />
        <Route path="/inspection" element={<Page><InspectionPage /></Page>} />
        <Route path="/inspection/history" element={<Page><InspectionHistoryPage /></Page>} />
        <Route path="/resources" element={<Page><ResourcesPage /></Page>} />
        <Route path="/operations" element={<Page><OperationsPage /></Page>} />
        <Route path="/migration" element={<Page><MigrationPage /></Page>} />
        <Route path="/alerts" element={<Page><AlertsPage /></Page>} />
        <Route path="/admin" element={<Page><AdminPage /></Page>} />
        <Route path="*" element={<Page><NotFoundPage /></Page>} />
      </Route>
    </Routes>
  )
}
