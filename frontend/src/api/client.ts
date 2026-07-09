import axios from 'axios'
import type { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios'

// API 客户端实例 — 直连后端（绕过 Vite proxy 的 SPA fallback 问题）
const apiClient: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8001/api/v1',
  timeout: 30_000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器：附加 JWT Token
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('access_token')
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

// 响应拦截器：统一错误处理 + 数据解包
apiClient.interceptors.response.use(
  (response) => {
    // 直接返回 data 层
    return response.data as never
  },
  (error: AxiosError<{ message?: string }>) => {
    if (!error.response) {
      return Promise.reject(new Error('网络错误，请检查后端服务是否运行'))
    }

    const { status, data } = error.response
    const message = data?.message ?? error.message

    switch (status) {
      case 401:
        localStorage.removeItem('access_token')
        window.location.href = '/login'
        return Promise.reject(new Error('登录已过期，请重新登录'))
      case 403:
        return Promise.reject(new Error('权限不足，无法执行该操作'))
      case 404:
        return Promise.reject(new Error('请求的资源不存在'))
      case 500:
        return Promise.reject(new Error('服务器内部错误，请稍后重试'))
      default:
        return Promise.reject(new Error(message || '请求失败'))
    }
  },
)

export default apiClient

// Named export alias for backward compatibility with existing imports
export { apiClient as httpClient }
