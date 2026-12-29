import { useCallback } from 'react'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { openCheckout } from '@/lib/razorpay'
import type {
  Booking,
  Checkout,
  CreatorBooking,
  CreatorSession,
  Me,
  Notification,
  Overview,
  Page,
  Recommendation,
  Session,
  SessionInput,
  WaitlistEntry,
} from '@/lib/types'
import { useAuth } from './auth'

export interface CatalogFilters {
  q: string
  category: string
  price: string
  sort: string
  page: number
}

const get = async <T>(url: string, params?: object) => (await api.get<T>(url, { params })).data

export const useCatalog = (filters: CatalogFilters) =>
  useQuery({
    queryKey: ['sessions', filters],
    queryFn: () => get<Page<Session>>('/sessions', filters),
    placeholderData: keepPreviousData,
  })

export const useRecommendations = (user: Me) =>
  useQuery({
    // The interests are part of the key, so changing them fetches a fresh list.
    queryKey: ['recommendations', user.id, user.interests],
    queryFn: () => get<Recommendation[]>('/recommendations'),
    placeholderData: keepPreviousData,
  })

export const useSession = (id: string) =>
  useQuery({ queryKey: ['session', id], queryFn: () => get<Session>(`/sessions/${id}`) })

export const useAuthOptions = () =>
  useQuery({
    queryKey: ['auth-options'],
    queryFn: () => get<{ providers: string[]; demo: boolean }>('/auth/options'),
  })

export function useBookings(scope: 'active' | 'past', page = 1, page_size = 12) {
  const { user } = useAuth()
  return useQuery({
    queryKey: ['bookings', scope, page, page_size],
    queryFn: () => get<Page<Booking>>('/bookings', { scope, page, page_size }),
    enabled: user !== null,
    placeholderData: keepPreviousData,
  })
}

// Offers are timed, so these two check for news while the page is open.
const POLL_MS = 15_000

export function useWaitlist() {
  const { user } = useAuth()
  return useQuery({
    queryKey: ['waitlist'],
    queryFn: () => get<WaitlistEntry[]>('/waitlist'),
    enabled: user !== null,
    refetchInterval: (query) => (query.state.data?.length ? POLL_MS : false),
  })
}

export function useNotifications() {
  const { user } = useAuth()
  return useQuery({
    queryKey: ['notifications'],
    queryFn: () => get<{ unread: number; results: Notification[] }>('/notifications'),
    enabled: user !== null,
    refetchInterval: POLL_MS,
  })
}

export function useMarkRead() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (up_to: number) => api.post('/notifications/read', { up_to }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['notifications'] }),
  })
}

export const useCreatorSessions = (page = 1) =>
  useQuery({
    queryKey: ['creator', 'sessions', page],
    queryFn: () => get<Page<CreatorSession>>('/creator/sessions', { page }),
    placeholderData: keepPreviousData,
  })

export const useCreatorSession = (id: string | undefined) =>
  useQuery({
    queryKey: ['creator', 'session', id],
    queryFn: () => get<CreatorSession>(`/creator/sessions/${id}`),
    enabled: id !== undefined,
  })

export const useCreatorBookings = (page: number) =>
  useQuery({
    queryKey: ['creator', 'bookings', page],
    queryFn: () => get<Page<CreatorBooking>>('/creator/bookings', { page }),
    placeholderData: keepPreviousData,
  })

export const useOverview = () =>
  useQuery({ queryKey: ['creator', 'overview'], queryFn: () => get<Overview>('/creator/overview') })

/** Seats, bookings and totals depend on each other, so refresh them together. */
export function useRefreshAll() {
  const client = useQueryClient()
  return useCallback(
    () =>
      Promise.all(
        ['sessions', 'session', 'recommendations', 'bookings', 'waitlist', 'creator'].map((key) =>
          client.invalidateQueries({ queryKey: [key] }),
        ),
      ),
    [client],
  )
}

/** Resolves to the confirmed booking, or null when the buyer closed the payment window. */
async function pay(booking: Booking, user: Me): Promise<Booking | null> {
  const checkout = (await api.post<Checkout>(`/bookings/${booking.id}/checkout`)).data
  const paid = await openCheckout(checkout, user)
  if (!paid) return null
  return (await api.post<Booking>('/payments/verify', paid)).data
}

export function useBook(user: Me | null) {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: async (sessionId: number) => {
      if (!user) throw new Error('Please sign in first.')
      const booking = (await api.post<Booking>('/bookings', { session_id: sessionId })).data
      return booking.status === 'confirmed' ? booking : pay(booking, user)
    },
    onSettled: refresh,
  })
}

export function usePay(user: Me) {
  const refresh = useRefreshAll()
  return useMutation({ mutationFn: (booking: Booking) => pay(booking, user), onSettled: refresh })
}

export function useJoinWaitlist() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: async (session_id: number) =>
      (await api.post<WaitlistEntry>('/waitlist', { session_id })).data,
    onSettled: refresh,
  })
}

export function useLeaveWaitlist() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: (sessionId: number) => api.delete(`/waitlist/${sessionId}`),
    onSettled: refresh,
  })
}

export function useCancelBooking() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: async (id: number) => (await api.post<Booking>(`/bookings/${id}/cancel`)).data,
    onSettled: refresh,
  })
}

const upload = async <T>(url: string, file: File) => {
  const form = new FormData()
  form.append('image', file)
  return (await api.post<T>(url, form)).data
}

export function useSaveSession(id?: string) {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: async (input: SessionInput) =>
      id
        ? (await api.patch<CreatorSession>(`/creator/sessions/${id}`, input)).data
        : (await api.post<CreatorSession>('/creator/sessions', input)).data,
    onSuccess: refresh,
  })
}

export function useUploadCover() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: ({ id, file }: { id: number; file: File }) =>
      upload<CreatorSession>(`/creator/sessions/${id}/cover`, file),
    onSuccess: refresh,
  })
}

export function useRemoveSession() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: ({ id, action }: { id: number; action: 'cancel' | 'delete' }) =>
      action === 'cancel'
        ? api.post(`/creator/sessions/${id}/cancel`)
        : api.delete(`/creator/sessions/${id}`),
    onSettled: refresh,
  })
}

export function useProfile() {
  const { setUser } = useAuth()
  const update = useMutation({
    mutationFn: async (input: Partial<Pick<Me, 'name' | 'bio' | 'interests'>>) =>
      (await api.patch<Me>('/me', input)).data,
    onSuccess: setUser,
  })
  const avatar = useMutation({
    mutationFn: (file: File) => upload<Me>('/me/avatar', file),
    onSuccess: setUser,
  })
  const becomeCreator = useMutation({
    mutationFn: async () => (await api.post<Me>('/me/become-creator')).data,
    onSuccess: setUser,
  })
  return { update, avatar, becomeCreator }
}
