import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import { Layout } from '@/components/layout'
import { PageLoader } from '@/components/states'
import { RequireAuth } from '@/features/auth'
import Home from '@/pages/home'
import NotFound from '@/pages/not-found'

const SessionDetail = lazy(() => import('@/pages/session-detail'))
const Login = lazy(() => import('@/pages/login'))
const AuthCallback = lazy(() => import('@/pages/auth-callback'))
const Dashboard = lazy(() => import('@/pages/dashboard'))
const BookingPage = lazy(() => import('@/pages/booking'))
const Journey = lazy(() => import('@/pages/journey'))
const CreatorDashboard = lazy(() => import('@/pages/creator-dashboard'))
const SessionEditor = lazy(() => import('@/pages/session-editor'))
const Privacy = lazy(() => import('@/pages/privacy'))

export default function App() {
  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="sessions/:id" element={<SessionDetail />} />
          <Route path="login" element={<Login />} />
          <Route path="auth/callback/:provider" element={<AuthCallback />} />
          <Route
            path="dashboard"
            element={
              <RequireAuth>
                <Dashboard />
              </RequireAuth>
            }
          />
          <Route
            path="bookings/:id"
            element={
              <RequireAuth>
                <BookingPage />
              </RequireAuth>
            }
          />
          <Route
            path="journey"
            element={
              <RequireAuth>
                <Journey />
              </RequireAuth>
            }
          />
          <Route
            path="creator"
            element={
              <RequireAuth role="creator">
                <CreatorDashboard />
              </RequireAuth>
            }
          />
          <Route
            path="creator/sessions/new"
            element={
              <RequireAuth role="creator">
                <SessionEditor />
              </RequireAuth>
            }
          />
          <Route
            path="creator/sessions/:id"
            element={
              <RequireAuth role="creator">
                <SessionEditor />
              </RequireAuth>
            }
          />
          <Route path="privacy" element={<Privacy />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </Suspense>
  )
}
