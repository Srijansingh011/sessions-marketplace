import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'
import { Cover } from '@/components/cover'
import { PrimaryButton } from '@/components/primary-button'
import { SessionSkeleton } from '@/components/skeletons'
import { ErrorState } from '@/components/states'
import { Reveal } from '@/components/reveal'
import { Button } from '@/components/ui/button'
import { UserAvatar } from '@/components/user-avatar'
import { useAuth } from '@/features/auth'
import { useBook, useBookings, useSession, useWaitlist } from '@/features/queries'
import { CreatorReviews } from '@/features/creator-reviews'
import { FavouriteButton } from '@/features/favourite-button'
import { WaitlistPanel } from '@/features/waitlist'
import { errorCode } from '@/lib/api'
import { CATEGORIES, formatDay, formatTime, priceLabel, timeZoneName } from '@/lib/format'
import type { Session } from '@/lib/types'
import NotFound from './not-found'

function BookingPanel({ session }: { session: Session }) {
  const { user, loading } = useAuth()
  const navigate = useNavigate()
  const book = useBook(user)
  const active = useBookings('active', 1, 50)
  const mine = active.data?.results.find((booking) => booking.session.id === session.id)

  const entry = useWaitlist().data?.find((item) => item.session.id === session.id)

  const started = new Date(session.starts_at) <= new Date()
  const paid = session.price_paise > 0

  const signIn = () => navigate('/login', { state: { from: `/sessions/${session.id}` } })
  const submit = () => {
    if (!user) return signIn()
    book.mutate(session.id, {
      onSuccess: (booking) => {
        if (booking?.status === 'confirmed') {
          navigate(`/bookings/${booking.id}`, { state: { isNew: true } })
        } else if (booking) {
          toast.warning('The session filled up while you were paying. Your refund is on its way.')
        } else toast.info('Payment not finished. Your seat is held for a few minutes.')
      },
    })
  }

  let action
  if (session.status === 'cancelled') {
    action = <p className="font-semibold text-destructive">This session was cancelled.</p>
  } else if (mine?.status === 'confirmed') {
    action = (
      <Button asChild size="lg" className="w-full">
        <Link to={`/bookings/${mine.id}`}>You have a seat. View ticket</Link>
      </Button>
    )
  } else if (started) {
    const ended = new Date(session.ends_at) <= new Date()
    action = (
      <p className="font-semibold">This session has {ended ? 'finished' : 'already started'}.</p>
    )
  } else if (user?.id === session.creator.id) {
    action = (
      <Button asChild size="lg" variant="outline" className="w-full">
        <Link to={`/creator/sessions/${session.id}`}>Edit your session</Link>
      </Button>
    )
  } else if ((session.seats_left === 0 || entry) && !mine) {
    action = (
      <WaitlistPanel
        session={session}
        entry={entry}
        signedIn={user !== null}
        busy={book.isPending || loading}
        onSignIn={signIn}
        onClaim={submit}
      />
    )
  } else {
    action = (
      <>
        <PrimaryButton className="w-full" disabled={book.isPending || loading} onClick={submit}>
          {book.isPending ? 'Booking your seat' : mine ? 'Finish payment' : 'Book now'}
        </PrimaryButton>
        <p className="mt-3 text-sm text-muted-foreground">
          {paid
            ? 'Pay securely with Razorpay. Full refund if you cancel before it starts.'
            : 'No payment needed. You can cancel any time before it starts.'}
        </p>
      </>
    )
  }

  return (
    <aside className="rounded-xl border bg-card p-6 lg:sticky lg:top-24">
      <p className="font-display text-4xl">{priceLabel(session.price_paise)}</p>
      <dl className="my-5 space-y-3 border-y py-5">
        {[
          ['Date', formatDay(session.starts_at)],
          ['Time', `${formatTime(session.starts_at)} ${timeZoneName()}`],
          ['Length', `${session.duration_minutes} minutes`],
          ['Seats left', `${session.seats_left} of ${session.capacity}`],
        ].map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4">
            <dt className="text-muted-foreground">{label}</dt>
            <dd className="text-right font-medium tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      {action}
    </aside>
  )
}

export default function SessionDetail() {
  const { id = '' } = useParams()
  const { data: session, error, isPending, refetch } = useSession(id)

  if (isPending) return <SessionSkeleton />
  if (!session) {
    if (errorCode(error) === 'not_found' || !/^\d+$/.test(id)) return <NotFound />
    return (
      <div className="mx-auto max-w-2xl px-4 py-20">
        <ErrorState error={error} onRetry={refetch} />
      </div>
    )
  }
  return (
    <div className="mx-auto max-w-6xl px-4 pt-8 sm:px-6">
      <Cover session={session} className="aspect-[16/9] rounded-xl sm:aspect-[3/1]" />
      <div className="mt-8 grid gap-x-10 gap-y-8 lg:grid-cols-[1fr_21rem] lg:grid-rows-[auto_1fr]">
        <article>
          <Reveal>
            <p className="text-muted-foreground">{CATEGORIES[session.category]}</p>
            <h1 className="mt-1 font-display text-4xl leading-tight sm:text-5xl">
              {session.title}
            </h1>
            <p className="mt-4 max-w-[60ch] text-xl text-muted-foreground">{session.summary}</p>
            <div className="mt-8 max-w-[65ch] text-[1.05rem] leading-relaxed whitespace-pre-line">
              {session.description}
            </div>
          </Reveal>
        </article>
        {/* Second in the page, so on a phone the booking comes before the reviews. */}
        <div className="lg:col-start-2 lg:row-span-2 lg:row-start-1">
          <BookingPanel session={session} />
        </div>
        <div>
          <Reveal index={1}>
            <section className="flex gap-4 border-t pt-8">
              <UserAvatar user={session.creator} className="size-14" />
              <div>
                <h2 className="text-lg font-semibold">{session.creator.name}</h2>
                {session.creator.bio && (
                  <p className="mt-1 max-w-[55ch] text-muted-foreground">{session.creator.bio}</p>
                )}
                <div className="mt-3">
                  <FavouriteButton creator={session.creator} />
                </div>
              </div>
            </section>
            <CreatorReviews creator={session.creator} />
          </Reveal>
        </div>
      </div>
    </div>
  )
}
