import { Link } from 'react-router-dom'
import SpotlightCard from '@/components/reactbits/SpotlightCard'
import { Cover } from '@/components/cover'
import { CATEGORIES, formatDay, formatTime, priceLabel } from '@/lib/format'
import type { Session } from '@/lib/types'

function seatsLabel(session: Session) {
  if (session.seats_left === 0) return 'Full'
  return session.seats_left <= 5 ? `${session.seats_left} seats left` : ''
}

export function SessionCard({ session }: { session: Session }) {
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
        className="group flex h-full flex-col rounded-xl focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        <Cover
          session={session}
          className="aspect-[16/10] rounded-t-xl [&>*]:transition-transform [&>*]:duration-700 group-hover:[&>*]:scale-105"
        />
        <div className="flex flex-1 flex-col p-5">
          <p className="flex justify-between gap-3 text-sm text-muted-foreground">
            <span>
              {formatDay(session.starts_at)}, {formatTime(session.starts_at)}
            </span>
            {seats && <span className="shrink-0 font-semibold text-rani">{seats}</span>}
          </p>
          <h3 className="mt-2 font-display text-[1.4rem] leading-tight decoration-marigold decoration-2 underline-offset-4 group-hover:underline">
            {session.title}
          </h3>
          <p className="mt-2 line-clamp-2 text-[0.95rem] text-muted-foreground">
            {session.summary}
          </p>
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
