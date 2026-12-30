import { Search, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useLocation, useSearchParams } from 'react-router-dom'
import GlideSelect from '@/components/reactbits/GlideSelect'
import ScrollVelocity from '@/components/reactbits/ScrollVelocity'
import { Reveal } from '@/components/reveal'
import { SessionCard } from '@/components/session-card'
import { CardGridSkeleton } from '@/components/skeletons'
import { EmptyState, ErrorState, Pager } from '@/components/states'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Hero } from '@/features/hero'
import { HowItWorks, TeachBand } from '@/features/landing-sections'
import { useCatalog } from '@/features/queries'
import { Recommendations } from '@/features/recommendations'
import { CATEGORIES, timeZoneName } from '@/lib/format'
import { PRAHARS, praharLabel, timeZone } from '@/lib/prahar'
import { GLIDE_THEME } from '@/lib/theme'

/** The categories drifting past; it speeds up with the page scroll. */
function CategoryBand() {
  return (
    <div
      aria-hidden="true"
      className="mt-10 overflow-hidden border-y bg-background/70 py-4 text-mist/70"
    >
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
  const prahar = PRAHARS.find(({ number }) => String(number) === params.get('prahar'))?.number
  const filters = {
    q: params.get('q') ?? '',
    category: params.get('category') ?? '',
    price: params.get('price') ?? '',
    sort: params.get('sort') ?? 'soonest',
    page: Math.max(1, Number(params.get('page')) || 1),
    ...(prahar && { prahar, tz: timeZone() }),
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

  const { hash } = useLocation()
  useEffect(() => {
    if (hash === '#sessions') document.getElementById('sessions')?.scrollIntoView()
  }, [hash, isPending])

  const clearFilters = () => {
    setSearch('')
    setParams({}, { replace: true })
  }

  return (
    <>
      <Hero prahar={prahar} onPrahar={(next) => update({ prahar: next ? String(next) : '' })} />
      <CategoryBand />
      <div className="bg-background/75 pb-20">
        <Recommendations />
        <section id="sessions" className="mx-auto max-w-6xl scroll-mt-20 px-4 pt-16 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2">
            <h2 className="font-display text-4xl">Upcoming sessions</h2>
            <p className="text-sm text-muted-foreground">Times are shown in {timeZoneName()}</p>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <div className="relative min-w-60 flex-1 max-sm:basis-full">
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
                className="h-10 bg-card pl-9 max-sm:h-11"
              />
            </div>
            <GlideSelect
              {...GLIDE_THEME}
              className="max-sm:flex-1 max-sm:[&>button]:h-11 max-sm:[&>button]:w-full"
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
              className="max-sm:flex-1 max-sm:[&>button]:h-11 max-sm:[&>button]:w-full"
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

          <div role="group" aria-label="Category" className="mt-4 flex gap-2 max-sm:-mx-4 max-sm:overflow-x-auto max-sm:px-4 max-sm:[scrollbar-width:none] sm:flex-wrap">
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
            {prahar && (
              <Button
                size="sm"
                variant="outline"
                className="max-sm:order-first"
                onClick={() => update({ prahar: '' })}
              >
                {praharLabel(prahar)}
                <X aria-label="Remove time filter" />
              </Button>
            )}
          </div>

          <div className="mt-8" aria-busy={isPending || isPlaceholderData}>
            {isPending ? (
              <CardGridSkeleton />
            ) : error && !data ? (
              <ErrorState error={error} onRetry={refetch} />
            ) : data.results.length === 0 ? (
              <EmptyState
                title={prahar ? `Nothing from ${praharLabel(prahar)} yet` : 'Nothing matches yet'}
                hour={prahar ? PRAHARS[prahar - 1].middle : undefined}
                action={
                  <Button variant="outline" onClick={clearFilters}>
                    Clear filters
                  </Button>
                }
              >
                {prahar
                  ? 'Try another time of day, or clear the filters to see every session.'
                  : 'Try another category or a shorter search.'}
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
        <HowItWorks />
        <TeachBand />
      </div>
    </>
  )
}
