import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'
import type { Me } from './types'

export interface AuthResult {
  access: string
  user: Me
}

// The access token lives in memory only, where injected scripts can't read it back from
// storage. The refresh token is an HttpOnly cookie that JavaScript never sees.
let accessToken: string | null = null
let onSignedOut: () => void = () => {}

export const setAccessToken = (token: string | null) => {
  accessToken = token
}
export const setSignedOutHandler = (handler: () => void) => {
  onSignedOut = handler
}

export const api = axios.create({ baseURL: '/api', timeout: 20_000 })

api.interceptors.request.use((config) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`
  return config
})

let refreshing: Promise<AuthResult> | null = null

/** Refresh tokens work once, so callers share one request, and tabs take turns. */
export function refreshSession(): Promise<AuthResult> {
  const run = async () => {
    const { data } = await axios.post<AuthResult>('/api/auth/refresh', null, { timeout: 20_000 })
    accessToken = data.access
    return data
  }
  refreshing ??= (navigator.locks ? navigator.locks.request('auth-refresh', run) : run()).finally(
    () => {
      refreshing = null
    },
  )
  return refreshing
}

api.interceptors.response.use(undefined, async (error: AxiosError) => {
  const request = error.config as (InternalAxiosRequestConfig & { retried?: boolean }) | undefined
  if (error.response?.status !== 401 || !request || request.retried || !accessToken) throw error
  request.retried = true
  try {
    await refreshSession()
  } catch (refreshError) {
    // Sign out only if the server said no. A dropped connection isn't a sign-out.
    if (axios.isAxiosError(refreshError) && refreshError.response?.status === 401) onSignedOut()
    throw error
  }
  return api(request)
})

interface ErrorBody {
  error?: { code: string; message: string; fields?: Record<string, string[]> }
}

const bodyOf = (error: unknown) =>
  axios.isAxiosError<ErrorBody>(error) ? error.response?.data?.error : undefined

export const errorCode = (error: unknown) => bodyOf(error)?.code

export function errorMessage(error: unknown): string {
  const body = bodyOf(error)
  if (body?.message) return body.message
  if (axios.isAxiosError(error) && !error.response) {
    return 'You seem to be offline. Check your connection and try again.'
  }
  if (error instanceof Error && !axios.isAxiosError(error)) return error.message
  return 'The server had a problem. Please try again.'
}

export function fieldErrors(error: unknown): Record<string, string> {
  const fields = bodyOf(error)?.fields ?? {}
  return Object.fromEntries(Object.entries(fields).map(([name, list]) => [name, [list].flat()[0]]))
}
