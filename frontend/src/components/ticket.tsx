import TearTicket from '@/components/reactbits/TearTicket'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { formatDay, formatTime, priceLabel } from '@/lib/format'
import type { Booking } from '@/lib/types'

/** Ticket for a confirmed booking. The stub can be torn off, just for fun. */
export function TicketDialog({
  booking,
  title,
  onClose,
}: {
  booking: Booking | null
  title: string
  onClose: () => void
}) {
  return (
    <Dialog open={booking !== null} onOpenChange={(open) => !open && onClose()}>
      {booking && (
        <DialogContent className="sm:max-w-[34rem]">
          <DialogHeader>
            <DialogTitle className="font-display text-2xl font-normal">{title}</DialogTitle>
            <DialogDescription>
              {formatDay(booking.session.starts_at)} at {formatTime(booking.session.starts_at)}. You
              will find this ticket under My bookings.
            </DialogDescription>
          </DialogHeader>
          <div className="flex justify-center overflow-hidden py-4">
            <TearTicket
              width={440}
              height={210}
              stubSize={120}
              background="#1d4a47"
              color="#f1f4f0"
              stubBackground="#f0a01e"
              borderColor="rgba(255,255,255,0.12)"
              ariaLabel="Tear off the ticket stub"
              stub={
                <div className="flex h-full flex-col items-center justify-center p-3 text-center text-ink">
                  <span className="text-sm">Seat for</span>
                  <span className="font-display text-3xl">1</span>
                  <span className="mt-2 text-sm font-semibold">
                    {priceLabel(booking.amount_paise)}
                  </span>
                </div>
              }
            >
              <div className="flex h-full flex-col justify-between p-5">
                <div>
                  <p className="text-sm text-mist/75">Prahar</p>
                  <p className="mt-1 line-clamp-2 font-display text-2xl leading-tight">
                    {booking.session.title}
                  </p>
                  <p className="mt-1 text-sm text-mist/75">with {booking.session.creator.name}</p>
                </div>
                <p className="flex justify-between text-sm">
                  <span>
                    {formatDay(booking.session.starts_at)}, {formatTime(booking.session.starts_at)}
                  </span>
                  <span className="tabular-nums">No. {String(booking.id).padStart(5, '0')}</span>
                </p>
              </div>
            </TearTicket>
          </div>
          {booking.meeting_url && (
            <Button asChild size="lg">
              <a href={booking.meeting_url} target="_blank" rel="noopener noreferrer">
                Open the meeting link
              </a>
            </Button>
          )}
        </DialogContent>
      )}
    </Dialog>
  )
}
