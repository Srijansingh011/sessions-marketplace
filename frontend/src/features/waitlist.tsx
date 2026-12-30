import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'
import { PrimaryButton } from '@/components/primary-button'
import { Reveal } from '@/components/reveal'
import { Button } from '@/components/ui/button'
import { formatDay, formatTime, priceLabel } from '@/lib/format'
import type { Session, WaitlistEntry } from '@/lib/types'
import { useJoinWaitlist, useLeaveWaitlist, useWaitlist } from './queries'

/** Time left on an offer, as m:ss. Fetches the new state once it reaches zero. */
function Countdown({ until }: { until: string }) {
  const client = useQueryClient()
  const remaining = () => Math.max(0, Math.ceil((Date.parse(until) - Date.now()) / 1000))
  const [seconds, setSeconds] = useState(remaining)
  useEffect(() => {
    const timer = setInterval(() => setSeconds(remaining()), 1000)
    return () => clearInterval(timer)
  })
  const over = seconds === 0
  useEffect(() => {
    if (over) client.invalidateQueries({ queryKey: ['waitlist'] })
  }, [over, client])
  return (
    <span role="timer" className="font-semibold text-marigold tabular-nums">
      {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}
    </span>
  )
}

function LeaveButton({ entry, className }: { entry: WaitlistEntry; className?: string }) {
  const leave = useLeaveWaitlist()
  const offered = entry.status === 'offered'
  return (
    <Button
      variant="outline"
      className={className}
      disabled={leave.isPending}
      onClick={() =>
        leave.mutate(entry.session.id, {
          onSuccess: () =>
            toast.success(offered ? 'Seat passed to the next person' : 'You left the waitlist'),
        })
      }
    >
      {offered ? 'Pass on this seat' : 'Leave waitlist'}
    </Button>
  )
}

/** Takes the place of "Book now" while a session is full or a seat is being offered. */
export function WaitlistPanel({
  session,
  entry,
  signedIn,
  busy,
  onSignIn,
  onClaim,
}: {
  session: Session
  entry: WaitlistEntry | undefined
  signedIn: boolean
  busy: boolean
  onSignIn: () => void
  onClaim: () => void
}) {
  const join = useJoinWaitlist()
  if (entry?.status === 'offered') {
    return (
      <div aria-live="polite">
        <p className="font-display text-2xl">A seat opened for you</p>
        <p className="mt-1 mb-4 text-sm text-muted-foreground">
          It is yours for <Countdown until={entry.offer_expires_at!} />. After that it goes to the
          next person.
        </p>
        <PrimaryButton className="w-full" disabled={busy} onClick={onClaim}>
          {busy ? 'Claiming your seat' : 'Claim your seat'}
        </PrimaryButton>
        <LeaveButton entry={entry} className="mt-3 w-full" />
      </div>
    )
  }
  if (entry) {
    return (
      <div aria-live="polite">
        <p className="font-display text-2xl">
          {entry.position === 1 ? "You're next in line" : `You're number ${entry.position} in line`}
        </p>
        <p className="mt-1 mb-4 text-sm text-muted-foreground">
          We'll notify you when a seat opens. You will have a limited time to claim it.
        </p>
        <LeaveButton entry={entry} className="w-full" />
      </div>
    )
  }
  return (
    <>
      <p className="mb-3 font-semibold text-rani">Fully booked</p>
      <PrimaryButton
        className="w-full"
        disabled={join.isPending}
        onClick={() => {
          if (!signedIn) return onSignIn()
          join.mutate(session.id, {
            onSuccess: () => toast.success("You're on the waitlist"),
          })
        }}
      >
        {join.isPending ? 'Joining' : 'Join waitlist'}
      </PrimaryButton>
      <p className="mt-3 text-sm text-muted-foreground">
        If someone cancels, the seat is offered to the first person in line. Joining is free.
      </p>
    </>
  )
}

/** Shown above the upcoming bookings; nothing when the person isn't waiting for anything. */
export function WaitlistSection() {
  const { data } = useWaitlist()
  if (!data?.length) return null
  return (
    <section aria-labelledby="waitlist" className="mb-8">
      <h2 id="waitlist" className="mb-3 font-display text-2xl">
        Waitlist
      </h2>
      <ul className="divide-y rounded-xl border bg-card">
        {data.map((entry, index) => (
          <li key={entry.id}>
            <Reveal
              index={index}
              className="flex flex-wrap items-center gap-x-5 gap-y-4 p-4 sm:p-5"
            >
              <div className="min-w-52 flex-1">
                <Link
                  to={`/sessions/${entry.session.id}`}
                  className="font-display text-xl hover:underline"
                >
                  {entry.session.title}
                </Link>
                <p className="mt-1 text-muted-foreground">
                  {formatDay(entry.session.starts_at)}, {formatTime(entry.session.starts_at)},{' '}
                  {priceLabel(entry.price_paise)}
                </p>
                <p className="mt-1 text-sm">
                  {entry.status === 'offered' ? (
                    <>
                      A seat is yours for <Countdown until={entry.offer_expires_at!} />
                    </>
                  ) : entry.position === 1 ? (
                    'Next in line'
                  ) : (
                    `Number ${entry.position} in line`
                  )}
                </p>
              </div>
              <div className="flex flex-wrap gap-2 max-sm:grid max-sm:w-full max-sm:auto-cols-fr max-sm:grid-flow-col">
                {entry.status === 'offered' && (
                  <Button asChild>
                    <Link to={`/sessions/${entry.session.id}`}>Claim your seat</Link>
                  </Button>
                )}
                <LeaveButton entry={entry} />
              </div>
            </Reveal>
          </li>
        ))}
      </ul>
    </section>
  )
}
