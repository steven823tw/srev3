import { create } from 'zustand'

interface Toast {
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  message: string
}

interface UIState {
  sidebarCollapsed: boolean
  theme: 'light' | 'dark'
  activeModal: string | null
  modalData: unknown
  toasts: Toast[]
  // Actions
  toggleSidebar: () => void
  setSidebarCollapsed: (collapsed: boolean) => void
  setTheme: (theme: 'light' | 'dark') => void
  openModal: (id: string, data?: unknown) => void
  closeModal: () => void
  addToast: (toast: Omit<Toast, 'id'>) => void
  removeToast: (id: string) => void
}

// UI 状态管理 Store：侧边栏、主题、弹窗、Toast 通知队列
export const useUIStore = create<UIState>((set) => ({
  sidebarCollapsed: false,
  theme: 'light',
  activeModal: null,
  modalData: undefined,
  toasts: [],

  toggleSidebar: () => set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),
  setSidebarCollapsed: (collapsed: boolean) => set({ sidebarCollapsed: collapsed }),
  setTheme: (theme: 'light' | 'dark') => set({ theme }),

  openModal: (id: string, data?: unknown) => set({ activeModal: id, modalData: data }),
  closeModal: () => set({ activeModal: null, modalData: undefined }),

  addToast: (toast: Omit<Toast, 'id'>) =>
    set((state) => ({
      toasts: [...state.toasts, { ...toast, id: `toast-${Date.now()}` }],
    })),

  removeToast: (id: string) =>
    set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
}))
