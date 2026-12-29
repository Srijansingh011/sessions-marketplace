import { Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import BlurText from '@/components/reactbits/BlurText'
import CrystalizedBall from '@/components/reactbits/CrystalizedBall'
import GlideSelect from '@/components/reactbits/GlideSelect'
import ScrollVelocity from '@/components/reactbits/ScrollVelocity'
import { PrimaryButton } from '@/components/primary-button'
import { Reveal } from '@/components/reveal'
import { SessionCard } from '@/components/session-card'
import { EmptyState, ErrorState, Pager } from '@/components/states'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/features/auth'
import { useCatalog } from '@/features/queries'
import { Recommendations } from '@/features/recommendations'
import { CATEGORIES, timeZoneName } from '@/lib/format'
import { images } from '@/lib/images'
import { GLIDE_THEME } from '@/lib/theme'

function Hero() {
  const { user, loading } = useAuth()
  const showSessions = () =>
    document.getElementById('sessions')?.scrollIntoView({ behavior: 'smooth' })
  return (
    <section className="relative isolate overflow-hidden">
      <div className="absolute inset-0 -z-10" aria-hidden="true">
        {images.hero && <img src={images.hero} alt="" className="size-full object-cover" />}
        {/* Keeps the text readable whatever the moving background is doing. */}
        <div className="absolute inset-0 bg-gradient-to-r from-background/85 via-background/40 to-transparent" />
      </div>
      <div
        aria-hidden="true"
        className="absolute top-1/2 right-[max(0rem,calc(50%-40rem))] -z-10 hidden size-[34rem] -translate-y-1/2 lg:block"
      >
        <CrystalizedBall color="#f0a01e" speed={0.7} />
      </div>
      <div className="mx-auto max-w-6xl px-4 py-24 sm:px-6 sm:py-36">
        <h1 className="max-w-2xl font-display text-[2.75rem] leading-[1.05] sm:text-6xl">
          <BlurText text="Find an hour that belongs to you" delay={70} distance={16} />
        </h1>
        <Reveal index={2}>
          <p className="mt-5 max-w-lg text-lg text-mist/85">
            Live meditation, yoga, breathwork and sound sessions, taught in small groups. Pick a
            time of day, book a seat, and join from home.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <PrimaryButton onClick={showSessions}>See upcoming sessions</PrimaryButton>
            {!user && !loading && (
              <Button
                asChild
                size="lg"
                variant="ghost"
                className="h-12 text-base text-mist hover:bg-mist/10 hover:text-mist"
              >
                <Link to="/login">Sign in to book</Link>
              </Button>
            )}
          </div>
        </Reveal>
      </div>
    </section>
  )
}

/** The categories drifting past; it speeds up with the page scroll. */
function CategoryBand() {
  return (
    <div aria-hidden="true" className="overflow-hidden border-y bg-background/70 py-4 text-mist/70">
      <ScrollVelocity
        texts={[Object.values(CATEGORIES).join(' • ')]}
        velocity={35}
        separator=" • "
        gap={12}
        fadeEdges
        scrollerClassName="!font-display !text-2xl !leading-normal !font-normal !tracking-normal sm:!text-3xl"
      />
    </div>
  )
}

export default function Home() {
  const [params, setParams] = useSearchParams()
  const filters = {
    q: params.get('q') ?? '',
    category: params.get('category') ?? '',
    price: params.get('price') ?? '',
    sort: params.get('sort') ?? 'soonest',
    page: Math.max(1, Number(params.get('page')) || 1),
  }
  const [search, setSearch] = useState(filters.q)
  const { data, error, isPending, isPlaceholderData, refetch } = useCatalog(filters)

  const update = (changes: Record<string, string>) =>
    setParams(
      (current) => {
        const next = new URLSearchParams(current)
        next.delete('page') // a changed filter always starts from the first page
        for (const [key, value] of Object.entries(changes)) {
          if (value) next.set(key, value)
          else next.delete(key)
        }
        return next
      },
      { replace: true, preventScrollReset: true },
    )

  useEffect(() => {
    if (search.trim() === filters.q) return
    const timer = setTimeout(() => update({ q: search.trim() }), 300)
    return () => clearTimeout(timer)
  })

  const clearFilters = () => {
    setSearch('')
    setParams({}, { replace: true })
  }

  return (
    <>
      <Hero />
      <CategoryBand />
      <div className="bg-background/75 pb-20">
        <Recommendations />
        <section id="sessions" className="mx-auto max-w-6xl scroll-mt-6 px-4 pt-14 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2">
            <h2 className="font-display text-3xl">Upcoming sessions</h2>
            <p className="text-sm text-muted-foreground">Times are shown in {timeZoneName()}</p>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <div className="relative min-w-60 flex-1">
              <Search
                className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden="true"
              />
              <Input
                type="search"
                aria-label="Search sessions"
                placeholder="Search by title or teacher"
                value={search}
                maxLength={100}
                onChange={(event) => setSearch(event.target.value)}
                className="h-10 bg-card pl-9"
              />
            </div>
            <GlideSelect
              {...GLIDE_THEME}
              ariaLabel="Price"
              value={filters.price || 'any'}
              onChange={(value) => update({ price: value === 'any' ? '' : value })}
              options={[
                { value: 'any', label: 'Any price' },
                { value: 'free', label: 'Free' },
                { value: 'paid', label: 'Paid' },
              ]}
            />
            <GlideSelect
              {...GLIDE_THEME}
              align="right"
              ariaLabel="Sort by"
              value={filters.sort}
              onChange={(value) => update({ sort: value === 'soonest' ? '' : value })}
              options={[
                { value: 'soonest', label: 'Soonest first' },
                { value: 'price_low', label: 'Lowest price' },
                { value: 'price_high', label: 'Highest price' },
              ]}
            />
          </div>

          <div role="group" aria-label="Category" className="mt-4 flex flex-wrap gap-2">
            {[['', 'All'], ...Object.entries(CATEGORIES)].map(([value, label]) => (
              <Button
                key={value}
                size="sm"
                variant={filters.category === value ? 'default' : 'secondary'}
                aria-pressed={filters.category === value}
                onClick={() => update({ category: value })}
              >
                {label}
              </Button>
            ))}
          </div>

          <div className="mt-8" aria-busy={isPending || isPlaceholderData}>
            {isPending ? (
              <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {Array.from({ length: 6 }, (_, index) => (
                  <Skeleton key={index} className="h-96 rounded-xl" />
                ))}
              </div>
            ) : error && !data ? (
              <ErrorState error={error} onRetry={refetch} />
            ) : data.results.length === 0 ? (
              <EmptyState
                title="Nothing matches yet"
                action={
                  <Button variant="outline" onClick={clearFilters}>
                    Clear filters
                  </Button>
                }
              >
                Try another category or a shorter search.
              </EmptyState>
            ) : (
              <>
                <ul
                  className={`grid gap-6 transition-opacity sm:grid-cols-2 lg:grid-cols-3 ${isPlaceholderData ? 'opacity-60' : ''}`}
                >
                  {data.results.map((session, index) => (
                    <li key={session.id}>
                      <Reveal className="h-full" index={index}>
                        <SessionCard session={session} />
                      </Reveal>
                    </li>
                  ))}
                </ul>
                <Pager
                  page={filters.page}
                  count={data.count}
                  onChange={(page) => update({ page: String(page) })}
                />
              </>
            )}
          </div>
        </section>
      </div>
    </>
  )
}
