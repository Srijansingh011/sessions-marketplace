import { useQueryClient } from '@tanstack/react-query'
import axios from 'axios'
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { PageLoader } from '@/components/states'
import {
  api,
  refreshSession,
  setAccessToken,
  setSignedOutHandler,
  type AuthResult,
} from '@/lib/api'
import type { Me, Role } from '@/lib/types'

// Only a hint that a refresh cookie may exist, so first-time visitors skip that request.
const HINT = 'has_session'
const RETURN_TO = 'return_to'

interface Auth {
  user: Me | null
  loading: boolean
  signIn: (result: AuthResult) => void
  signOut: () => Promise<void>
  setUser: (user: Me) => void
}

const AuthContext = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [user, setUser] = useState<Me | null>(null)
  const [loading, setLoading] = useState(() => localStorage.getItem(HINT) !== null)

  const clear = useCallback(() => {
    localStorage.removeItem(HINT)
    setAccessToken(null)
    setUser(null)
    queryClient.clear()
  }, [queryClient])

  useEffect(() => {
    setSignedOutHandler(clear)
    if (localStorage.getItem(HINT) === null) return
    refreshSession()
      .then((result) => setUser(result.user))
      .catch((error) => {
        if (axios.isAxiosError(error) && error.response?.status === 401) clear()
      })
      .finally(() => setLoading(false))
  }, [clear])

  const value = useMemo<Auth>(
    () => ({
      user,
      loading,
      setUser,
      signIn: (result) => {
        queryClient.clear()
        localStorage.setItem(HINT, '1')
        setAccessToken(result.access)
        setUser(result.user)
      },
      signOut: async () => {
        await api.post('/auth/logout')
        clear()
      },
    }),
    [user, loading, clear, queryClient],
  )
  return <AuthContext value={value}>{children}</AuthContext>
}

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside AuthProvider')
  return auth
}

export const rememberPath = (path: string) => sessionStorage.setItem(RETURN_TO, path)

export function takeReturnPath(user: Me) {
  const path = sessionStorage.getItem(RETURN_TO)
  sessionStorage.removeItem(RETURN_TO)
  // Same-site paths only, never "//evil.example".
  if (path && /^\/(?![/\\])/.test(path)) return path
  return user.role === 'creator' ? '/creator' : '/'
}

/** Route guard for the interface. The API enforces the same rules on its own. */
export function RequireAuth({ role, children }: { role?: Role; children: ReactNode }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <PageLoader />
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (role && user.role !== role) return <Navigate to="/dashboard?tab=profile" replace />
  return children
}
