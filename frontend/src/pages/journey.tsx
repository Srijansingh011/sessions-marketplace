import { ChevronLeft, ChevronRight, Lock } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import BlurText from '@/components/reactbits/BlurText'
import { Cover } from '@/components/cover'
import { Reveal } from '@/components/reveal'
import { Stars } from '@/components/stars'
import { JourneySkeleton } from '@/components/skeletons'
import { EmptyState, ErrorState } from '@/components/states'
import { Button } from '@/components/ui/button'
import { UserAvatar } from '@/components/user-avatar'
import { AfterSessionDialog } from '@/features/after-session'
import { FavouriteButton } from '@/features/favourite-button'
import { useFavourites, useJourney } from '@/features/queries'
import { CATEGORIES, formatDay, formatLength } from '@/lib/format'
import type { Booking, Journey } from '@/lib/types'

const monthStart = (date: Date, offset = 0) =>
  new Date(date.getFullYear(), date.getMonth() + offset, 1)

const monthName = (date: Date) =>
  date.toLocaleDateString('en-IN', { month: 'long', year: 'numeric' })

function Totals({ journey }: { journey: Journey }) {
  const items = [
    ['Sessions attended', String(journey.sessions)],
    ['Time invested', formatLength(journey.minutes)],
    ['Teachers', String(journey.teachers)],
  ]
  return (
    <dl className="grid gap-px overflow-hidden rounded-xl border bg-border max-sm:grid-cols-2 sm:grid-cols-3">
      {items.map(([label, value]) => (
        <div key={label} className="bg-card p-5 max-sm:nth-2:order-first max-sm:nth-2:col-span-2">
          <dt className="text-sm text-muted-foreground">{label}</dt>
          <dd className="mt-1 font-display text-4xl">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

/** One colour, because the bars compare amounts; every bar carries its own label. */
function TimeByPractice({ journey }: { journey: Journey }) {
  const longest = journey.by_category[0].minutes // sorted by the API
  return (
    <section aria-labelledby="practices" className="rounded-xl border bg-card p-5">
      <h2 id="practices" className="font-display text-2xl">
        Time by practice
      </h2>
      <ul className="mt-4 space-y-4">
        {journey.by_category.map(({ category, sessions, minutes }) => (
          <li key={category}>
            <div className="flex justify-between gap-3 text-sm">
              <span className="font-medium">{CATEGORIES[category]}</span>
              <span className="text-muted-foreground tabular-nums">
                {formatLength(minutes)}, {sessions} {sessions === 1 ? 'session' : 'sessions'}
              </span>
            </div>
            <div
              aria-hidden="true"
              className="mt-1.5 h-2 origin-left animate-in rounded-r-sm bg-marigold duration-700 slide-in-from-left-4 fade-in"
              style={{ width: `${Math.max(2, (minutes / longest) * 100)}%` }}
            />
          </li>
        ))}
      </ul>
    </section>
  )
}

function Activity({ bookings, onOpen }: { bookings: Booking[]; onOpen: (b: Booking) => void }) {
  return (
    <section aria-labelledby="activity">
      <h2 id="activity" className="mb-3 font-display text-2xl">
        Recent activity
      </h2>
      <ul className="divide-y rounded-xl border bg-card">
        {bookings.map((booking, index) => (
          <li key={booking.id}>
            <Reveal index={index} className="flex flex-wrap items-start gap-x-5 gap-y-4 p-4 sm:p-5">
              <Cover
                session={booking.session}
                className="hidden aspect-[4/3] w-24 shrink-0 rounded-md sm:block"
              />
              <div className="min-w-48 flex-1">
                <Link
                  to={`/sessions/${booking.session.id}`}
                  className="font-display text-xl hover:underline"
                >
                  {booking.session.title}
                </Link>
                <p className="mt-0.5 text-sm text-muted-foreground">
                  {formatDay(booking.session.starts_at)}, {booking.session.duration_minutes} min
                  with {booking.session.creator.name}
                </p>
                {booking.review && (
                  <p className="mt-2">
                    <Stars rating={booking.review.rating} />
                  </p>
                )}
                {booking.reflection && (
                  <p className="mt-2 flex gap-2 text-[0.95rem]">
                    <Lock
                      className="mt-1 size-3.5 shrink-0 text-marigold"
                      aria-label="Private reflection"
                    />
                    <span className="line-clamp-3 min-w-0 break-words whitespace-pre-line">
                      {booking.reflection}
                    </span>
                  </p>
                )}
              </div>
              <Button
                className="max-sm:w-full"
                variant={booking.review || booking.reflection ? 'outline' : 'default'}
                onClick={() => onOpen(booking)}
              >
                {booking.review || booking.reflection ? 'Edit' : 'Review and reflect'}
              </Button>
            </Reveal>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Favourites() {
  const { data } = useFavourites()
  return (
    <section aria-labelledby="favourites" className="rounded-xl border bg-card p-5">
      <h2 id="favourites" className="font-display text-2xl">
        Favourite teachers
      </h2>
      {data?.length ? (
        <ul className="mt-4 space-y-4">
          {data.map((creator) => (
            <li key={creator.id} className="flex items-center gap-3">
              <UserAvatar user={creator} className="size-10" />
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{creator.name}</p>
                <p className="text-sm text-muted-foreground">
                  {creator.upcoming_sessions} upcoming
                </p>
              </div>
              <FavouriteButton creator={creator} compact />
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-2 text-sm text-muted-foreground">
          Save a teacher you enjoyed, and their sessions will be recommended to you.
        </p>
      )}
    </section>
  )
}

export default function JourneyPage() {
  const [month, setMonth] = useState(() => monthStart(new Date()))
  const [open, setOpen] = useState<Booking | null>(null)
  const { data, error, isPending, refetch } = useJourney(month, monthStart(month, 1))
  const isCurrent = month >= monthStart(new Date())

  return (
    <div className="mx-auto max-w-6xl px-4 pt-10 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-4xl">
            <BlurText text="My Wellness Journey" delay={90} distance={14} />
          </h1>
          <p className="mt-2 min-h-6 text-muted-foreground">
            {data && data.all_time.sessions > 0
              ? `${data.all_time.sessions} ${data.all_time.sessions === 1 ? 'session' : 'sessions'} and ${formatLength(data.all_time.minutes)} since you joined`
              : 'Your finished sessions add up here.'}
          </p>
        </div>
        <div className="flex items-center gap-1 max-sm:w-full max-sm:justify-between">
          <Button
            size="icon"
            variant="ghost"
            aria-label="Previous month"
            onClick={() => setMonth(monthStart(month, -1))}
          >
            <ChevronLeft />
          </Button>
          <p aria-live="polite" className="min-w-36 text-center font-semibold">
            {monthName(month)}
          </p>
          <Button
            size="icon"
            variant="ghost"
            aria-label="Next month"
            disabled={isCurrent}
            onClick={() => setMonth(monthStart(month, 1))}
          >
            <ChevronRight />
          </Button>
        </div>
      </div>

      <div className="mt-8">
        {isPending ? (
          <JourneySkeleton />
        ) : error && !data ? (
          <ErrorState error={error} onRetry={refetch} />
        ) : (
          <div className="grid items-start gap-8 lg:grid-cols-[1fr_20rem]">
            <div className="space-y-8">
              {data.sessions > 0 ? (
                <>
                  <Totals journey={data} />
                  <Activity bookings={data.activity} onOpen={setOpen} />
                </>
              ) : (
                <EmptyState
                  title={`No finished sessions in ${monthName(month)}`}
                  action={
                    <Button asChild>
                      <Link to="/">Browse sessions</Link>
                    </Button>
                  }
                >
                  A session appears here once it ends. You can then rate it and write a reflection.
                </EmptyState>
              )}
            </div>
            <div className="space-y-6">
              {data.by_category.length > 0 && <TimeByPractice journey={data} />}
              <Favourites />
            </div>
          </div>
        )}
      </div>
      <AfterSessionDialog booking={open} onClose={() => setOpen(null)} />
    </div>
  )
}
