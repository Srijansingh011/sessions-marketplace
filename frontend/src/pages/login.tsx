import { useMutation } from '@tanstack/react-query'
import { Navigate, useLocation } from 'react-router-dom'
import Grainient from '@/components/reactbits/Grainient'
import { Photo } from '@/components/photo'
import { Arch } from '@/components/sky'
import { ErrorState, PageLoader } from '@/components/states'
import { Button } from '@/components/ui/button'
import { rememberPath, takeReturnPath, useAuth } from '@/features/auth'
import { useAuthOptions } from '@/features/queries'
import { api, type AuthResult } from '@/lib/api'
import { images } from '@/lib/images'
import type { Role } from '@/lib/types'

const PROVIDERS: Record<string, string> = { google: 'Google', github: 'GitHub' }

export default function Login() {
  const { user, loading, signIn } = useAuth()
  const from: string | undefined = useLocation().state?.from
  const options = useAuthOptions()

  const oauth = useMutation({
    mutationFn: async (provider: string) => {
      if (from) rememberPath(from)
      const { data } = await api.post<{ authorize_url: string }>(`/auth/${provider}/start`)
      window.location.assign(data.authorize_url)
    },
  })
  const demo = useMutation({
    mutationFn: async (role: Role) => (await api.post<AuthResult>('/auth/demo', { role })).data,
    onSuccess: signIn,
  })

  if (loading) return <PageLoader />
  if (user) return <Navigate to={from ?? takeReturnPath(user)} replace />

  const busy = oauth.isPending || oauth.isSuccess || demo.isPending
  return (
    <div className="mx-auto grid max-w-5xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-2 md:py-16">
      <Arch className="relative hidden aspect-[10/11] w-full self-center md:block">
        <Photo
          src={images.login}
          className="absolute inset-0 size-full object-cover"
          fallback={
            <div className="absolute inset-0" aria-hidden="true">
              <Grainient colors={['#10302f', '#b3245e', '#f0a01e']} angle={90} speed={0.4} />
            </div>
          }
        />
      </Arch>
      <div className="flex flex-col justify-center md:px-8">
        <h1 className="font-display text-4xl">Sign in to Prahar</h1>
        <p className="mt-3 text-muted-foreground">
          Book seats, keep your tickets in one place, or teach your own sessions. New here? Signing
          in creates your account.
        </p>
        <div className="mt-8 space-y-3">
          {options.isPending && <PageLoader />}
          {options.error && <ErrorState error={options.error} onRetry={options.refetch} />}
          {options.data?.providers.map((provider) => (
            <Button
              key={provider}
              size="lg"
              className="h-12 w-full text-base"
              disabled={busy}
              onClick={() => oauth.mutate(provider)}
            >
              Continue with {PROVIDERS[provider]}
            </Button>
          ))}
          {options.data?.providers.length === 0 && (
            <p className="rounded-lg bg-secondary p-4 text-sm">
              Google and GitHub sign-in appear here once their keys are set in the .env file. The
              README has the steps.
            </p>
          )}
        </div>
        {options.data?.demo && (
          <div className="mt-8 border-t pt-6">
            <h2 className="font-semibold">Try a demo account</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              For local evaluation only. Everyone shares these accounts.
            </p>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <Button variant="outline" disabled={busy} onClick={() => demo.mutate('user')}>
                Demo user
              </Button>
              <Button variant="outline" disabled={busy} onClick={() => demo.mutate('creator')}>
                Demo creator
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
