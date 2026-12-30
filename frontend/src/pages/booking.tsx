import { CalendarPlus, Check, Download, Video } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { Reveal } from '@/components/reveal'
import { BookingSkeleton } from '@/components/skeletons'
import { EmptyState, ErrorState } from '@/components/states'
import { Ticket } from '@/components/ticket'
import { Button } from '@/components/ui/button'
import { useBooking } from '@/features/queries'
import { errorCode } from '@/lib/api'
import { downloadCalendarFile, googleCalendarUrl } from '@/lib/calendar'
import { formatDay, formatPrice, formatTime, timeZoneName } from '@/lib/format'
import type { Booking } from '@/lib/types'
import NotFound from './not-found'

const NOT_CONFIRMED = {
  pending: ['Your payment is not finished', 'Finish it under My bookings to keep your seat.'],
  cancelled: ['This booking was cancelled', 'Your seat was released. Any payment is refunded.'],
  expired: [
    'This booking expired',
    'The payment was not finished in time, so the seat was released.',
  ],
} as const

function Confirmed({ booking, isNew }: { booking: Booking; isNew: boolean }) {
  const { session } = booking
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    if (isNew) heading.current?.focus() // so screen readers announce it
  }, [isNew])
  const over = new Date(session.ends_at) <= new Date()
  const details = [
    ['Date', formatDay(session.starts_at)],
    [
      'Time',
      `${formatTime(session.starts_at)} to ${formatTime(session.ends_at)} ${timeZoneName()}`,
    ],
    ['Teacher', session.creator.name],
    ['Paid', booking.amount_paise ? `${formatPrice(booking.amount_paise)} with Razorpay` : 'Free'],
    ['Booking number', String(booking.id).padStart(5, '0')],
  ]
  return (
    <div className="mx-auto max-w-3xl px-4 pt-12 sm:px-6">
      <div className="text-center">
        {isNew && (
          <span className="mx-auto mb-5 grid size-14 animate-in place-items-center rounded-full bg-marigold text-ink duration-500 zoom-in-75 fade-in">
            <Check className="size-7" aria-hidden="true" />
          </span>
        )}
        <h1 ref={heading} tabIndex={-1} className="font-display text-4xl outline-none sm:text-5xl">
          {isNew ? 'Your seat is booked' : 'Your ticket'}
        </h1>
        <p className="mx-auto mt-3 max-w-md text-lg text-muted-foreground">
          {over
            ? 'This session has finished. We hope it did you good.'
            : `See you on ${formatDay(session.starts_at)} at ${formatTime(session.starts_at)}.`}
        </p>
      </div>

      <Reveal className="mt-8" index={1}>
        <div className="hidden justify-center sm:flex">
          <Ticket booking={booking} />
        </div>
        <div className="flex justify-center sm:hidden">
          <Ticket booking={booking} width={Math.min(320, window.innerWidth - 32)} />
        </div>
      </Reveal>

      <Reveal className="mt-10 rounded-xl border bg-card p-6" index={2}>
        <dl className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
          {details.map(([label, value]) => (
            <div key={label}>
              <dt className="text-sm text-muted-foreground">{label}</dt>
              <dd className="mt-0.5 font-medium">{value}</dd>
            </div>
          ))}
        </dl>
        {!over && (
          <div className="mt-6 flex gap-3 border-t pt-6 max-sm:flex-col sm:flex-wrap">
            {booking.meeting_url && (
              <Button asChild>
                <a href={booking.meeting_url} target="_blank" rel="noopener noreferrer">
                  <Video aria-hidden="true" />
                  Open the meeting link
                </a>
              </Button>
            )}
            <Button asChild variant="outline">
              <a href={googleCalendarUrl(booking)} target="_blank" rel="noopener noreferrer">
                <CalendarPlus aria-hidden="true" />
                Add to Google Calendar
              </a>
            </Button>
            <Button variant="outline" onClick={() => downloadCalendarFile(booking)}>
              <Download aria-hidden="true" />
              Save calendar file
            </Button>
          </div>
        )}
      </Reveal>

      {!over && (
        <section aria-labelledby="before" className="mt-10">
          <h2 id="before" className="font-display text-2xl">
            Before you join
          </h2>
          <ul className="mt-3 list-disc space-y-1.5 pl-5 marker:text-marigold">
            <li>Find a quiet spot and open the meeting link a few minutes early.</li>
            <li>Your ticket and the link stay under My bookings.</li>
            <li>
              Plans change. You can cancel any time before it starts
              {booking.amount_paise > 0 && ' and get a full refund'}.
            </li>
          </ul>
        </section>
      )}
      <div className="mt-8 flex gap-3 max-sm:flex-col sm:flex-wrap">
        <Button asChild variant="secondary">
          <Link to="/dashboard">My bookings</Link>
        </Button>
        <Button asChild variant="ghost">
          <Link to="/#sessions">Browse more sessions</Link>
        </Button>
      </div>
    </div>
  )
}

export default function BookingPage() {
  const { id = '' } = useParams()
  const isNew = useLocation().state?.isNew === true
  const { data: booking, error, isPending, refetch } = useBooking(id)
  if (isPending) return <BookingSkeleton />
  if (!booking) {
    if (errorCode(error) === 'not_found' || !/^\d+$/.test(id)) return <NotFound />
    return (
      <div className="mx-auto max-w-2xl px-4 py-20">
        <ErrorState error={error} onRetry={refetch} />
      </div>
    )
  }
  if (booking.status === 'confirmed') return <Confirmed booking={booking} isNew={isNew} />
  const [title, text] = NOT_CONFIRMED[booking.status]
  return (
    <div className="mx-auto max-w-2xl px-4 py-20">
      <EmptyState
        title={title}
        action={
          <Button asChild>
            <Link to="/dashboard">Go to My bookings</Link>
          </Button>
        }
      >
        {text}
      </EmptyState>
    </div>
  )
}
