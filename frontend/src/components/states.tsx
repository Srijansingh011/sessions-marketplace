import type { ReactNode } from 'react'
import LatticeLoader from '@/components/reactbits/LatticeLoader'
import { Arch, Sky } from '@/components/sky'
import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/api'

export function PageLoader({ label = 'Loading' }: { label?: string }) {
  return (
    <div className="grid min-h-[50vh] place-items-center text-muted-foreground">
      <LatticeLoader label={label} showTimer={false} color="#f0a01e" />
    </div>
  )
}

export function EmptyState({
  title,
  children,
  action,
  hour = 7,
}: {
  title: string
  children: ReactNode
  action?: ReactNode
  /** Time of day in the little window */
  hour?: number
}) {
  return (
    <div className="rounded-xl border border-input px-6 py-12 text-center">
      <Arch className="relative mx-auto mb-5 aspect-[10/11] w-24">
        <Sky hour={hour} narrow />
      </Arch>
      <h2 className="font-display text-2xl">{title}</h2>
      <p className="mx-auto mt-2 max-w-md text-muted-foreground">{children}</p>
      {action && <div className="mt-6 flex justify-center">{action}</div>}
    </div>
  )
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  return (
    <div role="alert">
      <EmptyState
        title="This didn't load"
        hour={22}
        action={
          <Button variant="outline" onClick={onRetry}>
            Try again
          </Button>
        }
      >
        {errorMessage(error)}
      </EmptyState>
    </div>
  )
}

export function Pager({
  page,
  count,
  size = 12,
  onChange,
}: {
  page: number
  count: number
  size?: number
  onChange: (page: number) => void
}) {
  const pages = Math.ceil(count / size)
  if (pages <= 1) return null
  return (
    <nav aria-label="Pages" className="mt-8 flex items-center justify-center gap-4">
      <Button variant="outline" disabled={page <= 1} onClick={() => onChange(page - 1)}>
        Previous
      </Button>
      <span className="text-sm text-muted-foreground tabular-nums">
        Page {page} of {pages}
      </span>
      <Button variant="outline" disabled={page >= pages} onClick={() => onChange(page + 1)}>
        Next
      </Button>
    </nav>
  )
}
