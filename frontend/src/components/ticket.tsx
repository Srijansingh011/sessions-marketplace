import TearTicket from '@/components/reactbits/TearTicket'
import { formatDay, formatTime, priceLabel } from '@/lib/format'
import type { Booking } from '@/lib/types'

/** Ticket for a confirmed booking. The stub can be torn off, just for fun. */
export function Ticket({ booking, width = 440 }: { booking: Booking; width?: number }) {
  const { session } = booking
  return (
    <TearTicket
      width={width}
      height={210}
      stubSize={width < 400 ? 88 : 120}
      rotate={0}
      background="#1d4a47"
      color="#f1f4f0"
      stubBackground="#f0a01e"
      borderColor="rgba(255,255,255,0.12)"
      ariaLabel="Tear off the ticket stub"
      stub={
        <div className="flex h-full flex-col items-center justify-center p-2 text-center text-ink">
          <span className="text-sm">Seat for</span>
          <span className="font-display text-4xl leading-tight">1</span>
          <span className="mt-1 text-sm font-semibold">{priceLabel(booking.amount_paise)}</span>
        </div>
      }
    >
      <div className="flex h-full flex-col justify-between p-5">
        <div>
          <p className="text-sm text-mist/75">Prahar</p>
          <p className="mt-1 line-clamp-2 font-display text-2xl leading-tight">{session.title}</p>
          <p className="mt-1 text-sm text-mist/75">with {session.creator.name}</p>
        </div>
        <p className="flex flex-wrap justify-between gap-x-3 text-sm">
          <span>
            {formatDay(session.starts_at)}, {formatTime(session.starts_at)}
          </span>
          <span className="tabular-nums">No. {String(booking.id).padStart(5, '0')}</span>
        </p>
      </div>
    </TearTicket>
  )
}
