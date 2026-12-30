import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { toast } from 'sonner'
import { ConfirmHold } from '@/components/confirm-hold'
import { Cover } from '@/components/cover'
import { RowsSkeleton } from '@/components/skeletons'
import { EmptyState, ErrorState, Pager } from '@/components/states'
import BlurText from '@/components/reactbits/BlurText'
import { Reveal } from '@/components/reveal'
import { StatusBadge } from '@/components/status-badge'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useAuth } from '@/features/auth'
import { AfterSessionDialog } from '@/features/after-session'
import { ProfileForm } from '@/features/profile-form'
import { useBookings, useCancelBooking, usePay } from '@/features/queries'
import { WaitlistSection } from '@/features/waitlist'
import { formatDay, formatPrice, formatTime, priceLabel } from '@/lib/format'
import type { Booking, Me } from '@/lib/types'

function note(booking: Booking) {
  if (booking.refund_status === 'refunded') return 'Refunded in full'
  if (booking.refund_status === 'refund_pending') return 'Refund in progress'
  if (booking.status === 'pending' && booking.hold_expires_at) {
    return `Seat held until ${formatTime(booking.hold_expires_at)}`
  }
  return priceLabel(booking.amount_paise)
}

function BookingList({ scope, user }: { scope: 'active' | 'past'; user: Me }) {
  const [page, setPage] = useState(1)
  const { data, error, isPending, refetch } = useBookings(scope, page)
  const pay = usePay(user)
  const cancel = useCancelBooking()
  const navigate = useNavigate()
  const [reviewing, setReviewing] = useState<Booking | null>(null)
  const [cancelling, setCancelling] = useState<Booking | null>(null)

  if (isPending) return <RowsSkeleton />
  if (error && !data) return <ErrorState error={error} onRetry={refetch} />
  if (data.results.length === 0) {
    return (
      <EmptyState
        hour={scope === 'active' ? 7 : 19}
        title={scope === 'active' ? 'No upcoming bookings' : 'No past bookings'}
        action={
          <Button asChild>
            <Link to="/">Browse sessions</Link>
          </Button>
        }
      >
        {scope === 'active'
          ? 'Book a seat and it will show up here with its ticket.'
          : 'Sessions you have attended or cancelled will be listed here.'}
      </EmptyState>
    )
  }

  const finishPayment = (booking: Booking) =>
    pay.mutate(booking, {
      onSuccess: (result) => {
        if (result?.status === 'confirmed') {
          navigate(`/bookings/${result.id}`, { state: { isNew: true } })
        } else if (result) toast.warning('The seat was taken. Your refund is on its way.')
      },
    })

  return (
    <>
      <ul className="divide-y rounded-xl border bg-card">
        {data.results.map((booking, index) => (
          <li key={booking.id}>
            <Reveal
              index={index}
              className="flex flex-wrap items-center gap-x-5 gap-y-4 p-4 sm:p-5"
            >
              <Cover
                session={booking.session}
                className="hidden aspect-[4/3] w-28 shrink-0 rounded-md sm:block"
              />
              <div className="min-w-52 flex-1">
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                  <Link
                    to={`/sessions/${booking.session.id}`}
                    className="font-display text-xl hover:underline"
                  >
                    {booking.session.title}
                  </Link>
                  <StatusBadge status={booking.status} />
                </div>
                <p className="mt-1 text-muted-foreground">
                  {formatDay(booking.session.starts_at)}, {formatTime(booking.session.starts_at)}{' '}
                  with {booking.session.creator.name}
                </p>
                <p className="mt-1 text-sm">{note(booking)}</p>
              </div>
              {booking.completed && (
                <Button
                  variant="outline"
                  className="max-sm:w-full"
                  onClick={() => setReviewing(booking)}
                >
                  {booking.review || booking.reflection ? 'Edit review' : 'Review and reflect'}
                </Button>
              )}
              {scope === 'active' && (
                <div className="flex gap-2 max-sm:grid max-sm:w-full max-sm:auto-cols-fr max-sm:grid-flow-col">
                  {booking.status === 'confirmed' ? (
                    <Button asChild>
                      <Link to={`/bookings/${booking.id}`}>View ticket</Link>
                    </Button>
                  ) : (
                    <Button disabled={pay.isPending} onClick={() => finishPayment(booking)}>
                      Pay {formatPrice(booking.amount_paise)}
                    </Button>
                  )}
                  {new Date(booking.session.starts_at) > new Date() && (
                    <Button variant="outline" onClick={() => setCancelling(booking)}>
                      Cancel
                    </Button>
                  )}
                </div>
              )}
            </Reveal>
          </li>
        ))}
      </ul>
      <Pager page={page} count={data.count} onChange={setPage} />
      <AfterSessionDialog booking={reviewing} onClose={() => setReviewing(null)} />
      <ConfirmHold
        open={cancelling !== null}
        title="Cancel this booking?"
        action="cancel booking"
        busy={cancel.isPending}
        onClose={() => setCancelling(null)}
        onConfirm={() =>
          cancelling &&
          cancel.mutate(cancelling.id, {
            onSuccess: () => toast.success('Booking cancelled'),
            onSettled: () => setCancelling(null),
          })
        }
      >
        Your seat in {cancelling?.session.title} will be released.
        {cancelling?.status === 'confirmed' && cancelling.amount_paise > 0
          ? ` ${formatPrice(cancelling.amount_paise)} goes back to your original payment method.`
          : ''}
      </ConfirmHold>
    </>
  )
}

export default function Dashboard() {
  const user = useAuth().user!
  const [params, setParams] = useSearchParams()
  const requested = params.get('tab') ?? ''
  const tab = ['active', 'past', 'profile'].includes(requested) ? requested : 'active'
  return (
    <div className="mx-auto max-w-6xl px-4 pt-10 sm:px-6">
      <h1 className="font-display text-4xl">
        <BlurText text={`Namaste, ${user.name.split(' ')[0]}`} delay={90} distance={14} />
      </h1>
      <Tabs
        value={tab}
        onValueChange={(next) => setParams({ tab: next }, { replace: true })}
        className="mt-6 gap-6"
      >
        <TabsList>
          <TabsTrigger value="active">Upcoming</TabsTrigger>
          <TabsTrigger value="past">Past</TabsTrigger>
          <TabsTrigger value="profile">Profile</TabsTrigger>
        </TabsList>
        <TabsContent value="active">
          <WaitlistSection />
          <BookingList scope="active" user={user} />
        </TabsContent>
        <TabsContent value="past">
          <BookingList scope="past" user={user} />
        </TabsContent>
        <TabsContent value="profile">
          <ProfileForm user={user} />
        </TabsContent>
      </Tabs>
    </div>
  )
}
