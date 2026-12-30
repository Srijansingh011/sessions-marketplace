import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import CountUp from '@/components/reactbits/CountUp'
import { ConfirmHold } from '@/components/confirm-hold'
import { PrimaryButton } from '@/components/primary-button'
import { RowsSkeleton } from '@/components/skeletons'
import { EmptyState, ErrorState, Pager } from '@/components/states'
import { Reveal } from '@/components/reveal'
import { StatusBadge } from '@/components/status-badge'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  useCreatorBookings,
  useCreatorSessions,
  useOverview,
  useRemoveSession,
} from '@/features/queries'
import { formatDay, formatTime, priceLabel } from '@/lib/format'
import type { CreatorSession } from '@/lib/types'

function OverviewStrip() {
  const { data } = useOverview()
  const items = [
    { label: 'Upcoming sessions', value: data?.upcoming_sessions },
    { label: 'Confirmed bookings', value: data?.bookings },
    { label: 'Guests', value: data?.guests },
    { label: 'Booking value', value: data && data.revenue_paise / 100, prefix: '₹' },
  ]
  return (
    <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border bg-border lg:grid-cols-4">
      {items.map(({ label, value, prefix = '' }) => (
        <div key={label} className="bg-card p-5">
          <dt className="text-sm text-muted-foreground">{label}</dt>
          <dd className="mt-1 h-10 font-display text-3xl">
            {value !== undefined && (
              <CountUp to={value} prefix={prefix} separator="," duration={0.8} trigger="load" />
            )}
          </dd>
        </div>
      ))}
    </dl>
  )
}

function SessionsTable() {
  const [page, setPage] = useState(1)
  const { data, error, isPending, refetch } = useCreatorSessions(page)
  const remove = useRemoveSession()
  const [target, setTarget] = useState<CreatorSession | null>(null)
  const deleting = target?.status === 'draft'

  if (isPending) return <RowsSkeleton />
  if (error && !data) return <ErrorState error={error} onRetry={refetch} />
  if (data.results.length === 0) {
    return (
      <EmptyState
        title="Create your first session"
        action={
          <Button asChild>
            <Link to="/creator/sessions/new">New session</Link>
          </Button>
        }
      >
        Save it as a draft while you work on it, then publish when it is ready to book.
      </EmptyState>
    )
  }

  const editable = (session: CreatorSession) =>
    session.status === 'draft' ||
    (session.status === 'published' && new Date(session.starts_at) > new Date())
  const title = (session: CreatorSession) =>
    session.status === 'draft' ? (
      session.title
    ) : (
      <Link to={`/sessions/${session.id}`} className="hover:underline">
        {session.title}
      </Link>
    )

  return (
    <>
      {/* The table needs a wide screen. Below that, each session is a card with its buttons in view. */}
      <ul className="divide-y rounded-xl border bg-card lg:hidden">
        {data.results.map((session) => (
          <li key={session.id} className="flex flex-wrap items-center gap-x-5 gap-y-4 p-4 sm:p-5">
            <div className="min-w-56 flex-1">
              <div className="flex items-start justify-between gap-3">
                <p className="text-lg leading-snug font-medium">{title(session)}</p>
                <StatusBadge status={session.status} />
              </div>
              <p className="mt-1 text-muted-foreground">
                {formatDay(session.starts_at)}, {formatTime(session.starts_at)}
              </p>
              <p className="mt-1 text-sm tabular-nums">
                {priceLabel(session.price_paise)}, {session.seats_taken} of {session.capacity} booked
                {session.waitlist_size > 0 && (
                  <span className="text-marigold">, {session.waitlist_size} waiting</span>
                )}
              </p>
            </div>
            {editable(session) && (
              <div className="grid grid-cols-2 gap-2 max-sm:w-full">
                <Button asChild variant="outline">
                  <Link to={`/creator/sessions/${session.id}`}>Edit</Link>
                </Button>
                <Button variant="outline" onClick={() => setTarget(session)}>
                  {session.status === 'draft' ? 'Delete' : 'Cancel'}
                </Button>
              </div>
            )}
          </li>
        ))}
      </ul>
      <div className="overflow-x-auto rounded-xl border bg-card max-lg:hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="pl-5">Session</TableHead>
              <TableHead>Starts</TableHead>
              <TableHead>Price</TableHead>
              <TableHead>Booked</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="pr-5 text-right">
                <span className="sr-only">Actions</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.results.map((session) => (
              <TableRow key={session.id}>
                <TableCell className="min-w-48 pl-5 font-medium whitespace-normal">
                  {title(session)}
                </TableCell>
                <TableCell>
                  {formatDay(session.starts_at)}, {formatTime(session.starts_at)}
                </TableCell>
                <TableCell>{priceLabel(session.price_paise)}</TableCell>
                <TableCell className="tabular-nums">
                  {session.seats_taken} of {session.capacity}
                  {session.waitlist_size > 0 && (
                    <span className="block text-sm text-marigold">
                      {session.waitlist_size} waiting
                    </span>
                  )}
                </TableCell>
                <TableCell>
                  <StatusBadge status={session.status} />
                </TableCell>
                <TableCell className="pr-5 text-right">
                  {editable(session) && (
                    <>
                      <Button asChild size="sm" variant="ghost">
                        <Link to={`/creator/sessions/${session.id}`}>Edit</Link>
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => setTarget(session)}>
                        {session.status === 'draft' ? 'Delete' : 'Cancel'}
                      </Button>
                    </>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <Pager page={page} count={data.count} onChange={setPage} />
      <ConfirmHold
        open={target !== null}
        title={deleting ? 'Delete this draft?' : 'Cancel this session?'}
        action={deleting ? 'delete draft' : 'cancel session'}
        busy={remove.isPending}
        onClose={() => setTarget(null)}
        onConfirm={() =>
          target &&
          remove.mutate(
            { id: target.id, action: deleting ? 'delete' : 'cancel' },
            {
              onSuccess: () => toast.success(deleting ? 'Draft deleted' : 'Session cancelled'),
              onSettled: () => setTarget(null),
            },
          )
        }
      >
        {deleting
          ? `${target?.title} will be removed for good.`
          : `${target?.title} will close, and everyone who paid gets a full refund. This can't be undone.`}
      </ConfirmHold>
    </>
  )
}

function BookingsTable() {
  const [page, setPage] = useState(1)
  const { data, error, isPending, refetch } = useCreatorBookings(page)
  if (isPending) return <RowsSkeleton />
  if (error && !data) return <ErrorState error={error} onRetry={refetch} />
  if (data.results.length === 0) {
    return (
      <EmptyState title="No bookings yet">
        When someone books one of your sessions, they will appear here.
      </EmptyState>
    )
  }
  return (
    <>
      <ul className="divide-y rounded-xl border bg-card md:hidden">
        {data.results.map((booking) => (
          <li key={booking.id} className="p-4">
            <div className="flex items-start justify-between gap-3">
              <p className="min-w-0 font-medium break-words">{booking.guest.name}</p>
              <StatusBadge status={booking.status} />
            </div>
            <p className="mt-1 text-muted-foreground">{booking.session.title}</p>
            <p className="mt-1 text-sm">
              {priceLabel(booking.amount_paise)}, booked on {formatDay(booking.created_at)}
            </p>
          </li>
        ))}
      </ul>
      <div className="overflow-x-auto rounded-xl border bg-card max-md:hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="pl-5">Guest</TableHead>
              <TableHead>Session</TableHead>
              <TableHead>Booked on</TableHead>
              <TableHead>Amount</TableHead>
              <TableHead className="pr-5">Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.results.map((booking) => (
              <TableRow key={booking.id}>
                <TableCell className="pl-5 font-medium">{booking.guest.name}</TableCell>
                <TableCell className="min-w-48 whitespace-normal">
                  {booking.session.title}
                </TableCell>
                <TableCell>{formatDay(booking.created_at)}</TableCell>
                <TableCell>{priceLabel(booking.amount_paise)}</TableCell>
                <TableCell className="pr-5">
                  <StatusBadge status={booking.status} />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <Pager page={page} count={data.count} onChange={setPage} />
    </>
  )
}

export default function CreatorDashboard() {
  const navigate = useNavigate()
  return (
    <div className="mx-auto max-w-6xl px-4 pt-10 sm:px-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="font-display text-[clamp(1.25rem,7vw,1.65rem)] whitespace-nowrap sm:text-4xl">Your sessions</h1>
        <PrimaryButton
          size="sm"
          className="whitespace-nowrap max-sm:min-h-11"
          onClick={() => navigate('/creator/sessions/new')}
        >
          New session
        </PrimaryButton>
      </div>
      <Reveal className="mt-6">
        <OverviewStrip />
      </Reveal>
      <Tabs defaultValue="sessions" className="mt-8 gap-6">
        <TabsList>
          <TabsTrigger value="sessions">Sessions</TabsTrigger>
          <TabsTrigger value="bookings">Bookings</TabsTrigger>
        </TabsList>
        <TabsContent value="sessions">
          <SessionsTable />
        </TabsContent>
        <TabsContent value="bookings">
          <BookingsTable />
        </TabsContent>
      </Tabs>
    </div>
  )
}
