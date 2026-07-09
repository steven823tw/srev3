import { create } from 'zustand'
import type { User } from '@/types'

interface AuthState {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  // 登录方法
  login: (user: User, token: string) => void
  // 更新用户信息
  setUser: (user: User) => void
  // 登出方法
  logout: () => void
}

// 认证状态管理 Store
export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: localStorage.getItem('access_token'),
  isAuthenticated: !!localStorage.getItem('access_token'),

  login: (user: User, token: string) => {
    localStorage.setItem('access_token', token)
    set({ user, token, isAuthenticated: true })
  },

  setUser: (user: User) => {
    set({ user })
  },

  logout: () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    set({ user: null, token: null, isAuthenticated: false })
  },
}))
