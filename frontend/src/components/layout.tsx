import { useEffect } from 'react'
import { CalendarDays, LayoutDashboard, Sprout, Ticket } from 'lucide-react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { Backdrop } from '@/components/backdrop'
import ClickSpark from '@/components/reactbits/ClickSpark'
import { UserAvatar } from '@/components/user-avatar'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useAuth } from '@/features/auth'
import { NotificationBell } from '@/features/notifications'
import { errorMessage } from '@/lib/api'

function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5 rounded-md font-display text-2xl">
      <img src="/favicon.svg" alt="" className="size-8" />
      Prahar
    </Link>
  )
}

const navLink = ({ isActive }: { isActive: boolean }) =>
  `rounded-md px-3 py-2 text-[0.95rem] hover:bg-secondary ${isActive ? 'font-semibold' : ''}`

function AccountMenu() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()
  if (!user) return null
  const leave = () =>
    signOut()
      .then(() => navigate('/'))
      .catch((error) => toast.error(errorMessage(error)))
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label="Account menu"
        className="rounded-full focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        <UserAvatar user={user} className="size-9" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuLabel>
          <span className="block truncate">{user.name}</span>
          <span className="block truncate font-normal text-muted-foreground">{user.email}</span>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem asChild>
          <Link to="/dashboard">My bookings</Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild>
          <Link to="/journey">My Wellness Journey</Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild>
          <Link to="/dashboard?tab=profile">Profile</Link>
        </DropdownMenuItem>
        {user.role === 'creator' && (
          <DropdownMenuItem asChild>
            <Link to="/creator">Creator dashboard</Link>
          </DropdownMenuItem>
        )}
        <DropdownMenuSeparator />
        <DropdownMenuItem onSelect={leave}>Sign out</DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

/** Phones have no room for the links in the header, so signed-in people get them here. */
function PhoneMenu({ creator }: { creator: boolean }) {
  const items = [
    { to: '/', label: 'Sessions', icon: CalendarDays },
    { to: '/dashboard', label: 'Bookings', icon: Ticket },
    { to: '/journey', label: 'Journey', icon: Sprout },
    ...(creator ? [{ to: '/creator', label: 'Teach', icon: LayoutDashboard }] : []),
  ]
  return (
    <nav
      aria-label="Phone menu"
      className="fixed inset-x-0 bottom-0 z-30 flex border-t bg-background/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-md md:hidden"
    >
      {items.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === '/'}
          className={({ isActive }) =>
            `flex h-16 flex-1 flex-col items-center justify-center gap-1 text-xs font-medium focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none focus-visible:ring-inset ${isActive ? 'text-marigold' : 'text-muted-foreground'}`
          }
        >
          <Icon className="size-5" aria-hidden="true" />
          {label}
        </NavLink>
      ))}
    </nav>
  )
}

export function Layout() {
  const { user, loading } = useAuth()
  const { pathname, hash } = useLocation()
  useEffect(() => {
    if (hash) return // the page scrolls to that part itself
    // Braces matter: newer browsers return a promise here, which React would call as cleanup.
    window.scrollTo(0, 0)
  }, [pathname, hash])
  return (
    <ClickSpark sparkColor="#f0a01e" sparkCount={10} sparkRadius={26}>
      <div className={`flex min-h-dvh flex-col ${user ? 'max-md:pb-16' : ''}`}>
        <Backdrop />
        <a
          href="#main"
          className="sr-only z-50 rounded-md bg-ink px-4 py-2 text-mist focus:not-sr-only focus:absolute focus:top-3 focus:left-3"
        >
          Skip to content
        </a>
        <header className="sticky top-0 z-30 border-b bg-background/80 backdrop-blur-md">
          <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
            <Logo />
            <nav aria-label="Main" className="flex items-center gap-1">
              <div className="hidden md:flex">
                <NavLink to="/" end className={navLink}>
                  Sessions
                </NavLink>
                {user && (
                  <>
                    <NavLink to="/dashboard" className={navLink}>
                      My bookings
                    </NavLink>
                    <NavLink to="/journey" className={navLink}>
                      My journey
                    </NavLink>
                  </>
                )}
                {user?.role === 'creator' && (
                  <NavLink to="/creator" className={navLink}>
                    Creator dashboard
                  </NavLink>
                )}
              </div>
              <div className="ml-2 flex min-w-9 items-center justify-end gap-2">
                {user ? (
                  <>
                    <NotificationBell />
                    <AccountMenu />
                  </>
                ) : (
                  !loading && (
                    <Button asChild>
                      <Link to="/login" state={{ from: pathname }}>
                        Sign in
                      </Link>
                    </Button>
                  )
                )}
              </div>
            </nav>
          </div>
        </header>
        <main id="main" className={`flex-1 overflow-x-clip ${pathname === '/' ? '' : 'pb-20'}`}>
          <Outlet />
        </main>
        <footer className="border-t bg-background/75">
          <div className="mx-auto flex max-w-6xl flex-wrap justify-between gap-x-12 gap-y-6 px-4 py-12 sm:px-6">
            <div>
              <p className="font-display text-2xl">
                Prahar{' '}
                <span lang="hi" className="text-muted-foreground">
                  प्रहर
                </span>
              </p>
              <p className="mt-2 max-w-sm text-sm text-muted-foreground">
                One of the eight watches that divide a day in the Indian tradition, each about three
                hours long.
              </p>
            </div>
            <nav
              aria-label="Footer"
              className="flex flex-wrap gap-x-6 gap-y-2 text-sm max-sm:[&>a]:py-2"
            >
              <Link to="/#sessions" className="hover:underline">
                Sessions
              </Link>
              <Link to={user ? '/dashboard' : '/login'} className="hover:underline">
                {user ? 'My bookings' : 'Sign in'}
              </Link>
              {user && (
                <Link to="/journey" className="hover:underline">
                  My Wellness Journey
                </Link>
              )}
              <Link to="/privacy" className="hover:underline">
                Privacy
              </Link>
            </nav>
          </div>
        </footer>
        {user && <PhoneMenu creator={user.role === 'creator'} />}
      </div>
    </ClickSpark>
  )
}
