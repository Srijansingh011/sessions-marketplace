import { Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import SpotlightCard from '@/components/reactbits/SpotlightCard'
import { Cover } from '@/components/cover'
import { CATEGORIES, formatDay, formatTime, priceLabel } from '@/lib/format'
import type { Session } from '@/lib/types'

function seatsLabel(session: Session) {
  if (session.seats_left === 0) return 'Full, join waitlist'
  if (session.seats_left === 1) return '1 seat left'
  return session.seats_left <= 5 ? `${session.seats_left} seats left` : ''
}

/** Every session looks the same everywhere. `reason` says why it was recommended. */
export function SessionCard({ session, reason }: { session: Session; reason?: string }) {
  const seats = seatsLabel(session)
  return (
    <SpotlightCard
      theme="dark"
      spotlightColor="#f0a01e"
      proximity={0}
      className="h-full transition-[translate,border-color] duration-300 hover:-translate-y-1.5 hover:!border-marigold/60 !rounded-xl !border !border-border !bg-card !p-0 !text-foreground !shadow-none"
    >
      <Link
        to={`/sessions/${session.id}`}
        className="group relative flex h-full flex-col overflow-hidden rounded-xl focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        <Cover
          session={session}
          className="aspect-[16/10] [&>*]:transition-transform [&>*]:duration-700 group-hover:[&>*]:scale-105"
        />
        {reason && (
          <span className="absolute top-3 left-3 rounded-full bg-marigold px-3 py-1 text-xs font-semibold text-ink">
            Recommended
          </span>
        )}
        <div className="flex flex-1 flex-col p-5">
          <p className="flex justify-between gap-3 text-sm text-muted-foreground">
            <span>
              {formatDay(session.starts_at)}, {formatTime(session.starts_at)}
            </span>
            {seats && <span className="shrink-0 font-semibold text-rani">{seats}</span>}
          </p>
          <h3 className="mt-2 line-clamp-2 font-display text-2xl leading-tight decoration-marigold decoration-2 underline-offset-4 group-hover:underline">
            {session.title}
          </h3>
          <p className="mt-1 text-sm text-muted-foreground">with {session.creator.name}</p>
          <p className="mt-3 line-clamp-2 text-[0.95rem]">{session.summary}</p>
          {reason && (
            <p className="mt-3 flex items-start gap-2 text-sm text-marigold">
              <Sparkles className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
              {reason}
            </p>
          )}
          <p className="mt-auto flex items-baseline justify-between gap-3 pt-5 text-sm">
            <span className="text-muted-foreground">
              {CATEGORIES[session.category]}, {session.duration_minutes} min
            </span>
            <span className="text-base font-semibold">{priceLabel(session.price_paise)}</span>
          </p>
        </div>
      </Link>
    </SpotlightCard>
  )
}
