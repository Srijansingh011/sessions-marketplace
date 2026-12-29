import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { EmptyState, PageLoader } from '@/components/states'
import { Button } from '@/components/ui/button'
import { takeReturnPath, useAuth } from '@/features/auth'
import { api, errorMessage, type AuthResult } from '@/lib/api'

export default function AuthCallback() {
  const { provider } = useParams()
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const { signIn } = useAuth()
  const [problem, setProblem] = useState('')
  const sent = useRef(false)

  useEffect(() => {
    if (sent.current) return // the code works once, and StrictMode runs effects twice
    sent.current = true
    const code = params.get('code')
    const state = params.get('state')
    if (!code || !state) {
      setProblem('Sign-in was cancelled before it finished.')
      return
    }
    api
      .post<AuthResult>(`/auth/${provider}/callback`, { code, state })
      .then(({ data }) => {
        signIn(data)
        navigate(takeReturnPath(data.user), { replace: true })
      })
      .catch((error) => setProblem(errorMessage(error)))
  }, [params, provider, signIn, navigate])

  if (!problem) return <PageLoader label="Signing you in" />
  return (
    <div className="mx-auto max-w-2xl px-4 py-20">
      <EmptyState
        title="You're not signed in"
        action={
          <Button asChild>
            <Link to="/login">Back to sign in</Link>
          </Button>
        }
      >
        {problem}
      </EmptyState>
    </div>
  )
}
