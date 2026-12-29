import { Badge } from '@/components/ui/badge'
import type { BookingStatus, SessionStatus } from '@/lib/types'

const STYLES: Record<BookingStatus | SessionStatus, [string, string]> = {
  confirmed: ['Confirmed', 'bg-[#17483a] text-[#a9ecce]'],
  published: ['Published', 'bg-[#17483a] text-[#a9ecce]'],
  pending: ['Awaiting payment', 'bg-[#4d3609] text-[#ffd68a]'],
  draft: ['Draft', 'bg-secondary text-foreground'],
  cancelled: ['Cancelled', 'bg-[#50202a] text-[#ffb9c2]'],
  expired: ['Expired', 'bg-secondary text-muted-foreground'],
}

export function StatusBadge({ status }: { status: BookingStatus | SessionStatus }) {
  const [label, style] = STYLES[status]
  return <Badge className={style}>{label}</Badge>
}
