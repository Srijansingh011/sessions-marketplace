import { Bell } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { formatDay, formatTime } from '@/lib/format'
import { useMarkRead, useNotifications, useRefreshAll } from './queries'

export function NotificationBell() {
  const { data } = useNotifications()
  const markRead = useMarkRead()
  const refresh = useRefreshAll()
  const navigate = useNavigate()
  const newest = data?.results[0]
  const lastSeen = useRef<number | null>(null)

  // Announce what arrives while the page is open, but not what was already there.
  useEffect(() => {
    if (!data) return
    const previous = lastSeen.current
    lastSeen.current = newest?.id ?? 0
    if (previous === null || !newest || newest.id <= previous) return
    refresh()
    toast(newest.title, {
      description: newest.body,
      duration: 12_000,
      action: newest.session_id
        ? { label: 'View', onClick: () => navigate(`/sessions/${newest.session_id}`) }
        : undefined,
    })
  }, [data, newest, navigate, refresh])

  const unread = data?.unread ?? 0
  return (
    <DropdownMenu onOpenChange={(open) => open && unread && newest && markRead.mutate(newest.id)}>
      <DropdownMenuTrigger
        aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
        className="relative grid size-9 place-items-center rounded-full hover:bg-secondary focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        <Bell className="size-5" aria-hidden="true" />
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 grid h-4.5 min-w-4.5 place-items-center rounded-full bg-marigold px-1 text-[0.7rem] font-bold text-ink">
            {unread > 9 ? '9+' : unread}
          </span>
        )}
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="max-h-96 w-80 overflow-y-auto">
        <DropdownMenuLabel>Notifications</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {!data?.results.length && (
          <p className="px-2 py-4 text-sm text-muted-foreground">
            Nothing yet. Waitlist offers and cancelled sessions show up here.
          </p>
        )}
        {data?.results.map((note) => {
          const content = (
            <>
              <span className="font-medium">{note.title}</span>
              <span className="text-muted-foreground">{note.body}</span>
              <span className="text-xs text-muted-foreground">
                {formatDay(note.created_at)}, {formatTime(note.created_at)}
              </span>
            </>
          )
          const layout = 'flex flex-col items-start gap-0.5 whitespace-normal'
          return note.session_id ? (
            <DropdownMenuItem key={note.id} asChild>
              <Link to={`/sessions/${note.session_id}`} className={layout}>
                {content}
              </Link>
            </DropdownMenuItem>
          ) : (
            <DropdownMenuItem key={note.id} className={layout}>
              {content}
            </DropdownMenuItem>
          )
        })}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
