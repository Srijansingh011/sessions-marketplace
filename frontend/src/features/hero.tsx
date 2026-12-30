import { Link } from 'react-router-dom'
import { Photo } from '@/components/photo'
import { PrimaryButton } from '@/components/primary-button'
import BlurText from '@/components/reactbits/BlurText'
import CrystalizedBall from '@/components/reactbits/CrystalizedBall'
import { Reveal } from '@/components/reveal'
import { Button } from '@/components/ui/button'
import { images } from '@/lib/images'
import { hourLabel, PRAHARS, praharAt, praharLabel } from '@/lib/prahar'
import { useAuth } from './auth'

/** The opening screen, with a time-of-day filter for the sessions below. */
export function Hero({
  prahar,
  onPrahar,
}: {
  prahar: number | undefined
  onPrahar: (prahar: number | undefined) => void
}) {
  const { user, loading } = useAuth()
  const now = new Date()
  const showSessions = () =>
    document.getElementById('sessions')?.scrollIntoView({ behavior: 'smooth' })
  return (
    <section className="relative isolate">
      <div className="absolute inset-0 -z-10" aria-hidden="true">
        {/* See-through and faded at the bottom, so the moving glow still shows. */}
        <Photo
          src={images.hero}
          className="size-full [mask-image:linear-gradient(#000_70%,transparent)] object-cover object-[72%_50%] opacity-75"
        />
        {/* Keeps the text readable whatever the moving background is doing. */}
        <div className="absolute inset-0 bg-gradient-to-r from-background/85 via-background/45 to-transparent" />
      </div>
      <div className="mx-auto grid max-w-6xl items-center gap-8 px-4 pt-10 sm:gap-12 pb-6 sm:px-6 md:pt-14 lg:grid-cols-[1.05fr_1fr] lg:gap-16">
        <div>
          <h1 className="max-w-xl font-display text-5xl leading-[1.08] sm:text-6xl lg:text-[4.25rem]">
            <BlurText text="Find an hour that belongs to you" delay={70} distance={16} />
          </h1>
          <Reveal index={2}>
            <p className="mt-6 max-w-md text-lg">
              Live meditation, yoga, breathwork and sound sessions in small groups. Pick a time of
              day, book a seat, and join from home.
            </p>
            <div className="mt-8 flex gap-3 max-sm:flex-col sm:items-center">
              <PrimaryButton onClick={showSessions}>
                {prahar ? `See ${praharLabel(prahar)}` : 'See upcoming sessions'}
              </PrimaryButton>
              {!user && !loading && (
                <Button
                  asChild
                  size="lg"
                  variant="ghost"
                  className="h-12 text-base max-sm:border max-sm:border-input max-sm:bg-card/70"
                >
                  <Link to="/login">Sign in to book</Link>
                </Button>
              )}
            </div>
          </Reveal>
        </div>

        <div>
          <div aria-hidden="true" className="mx-auto aspect-square w-full max-w-[17rem] sm:max-w-[30rem]">
            <CrystalizedBall color="#f0a01e" speed={0.7} />
          </div>
          <div role="group" aria-labelledby="time-of-day" className="mx-auto mt-6 max-w-[28rem]">
            <p id="time-of-day" className="text-center text-sm">
              When would you like to practise?
            </p>
            <div className="mt-3 grid grid-cols-4 gap-1.5 sm:grid-cols-8">
              {PRAHARS.map(({ number, from }) => {
                const chosen = number === prahar
                const current = !prahar && number === praharAt(now)
                return (
                  <button
                    key={number}
                    type="button"
                    aria-pressed={chosen}
                    aria-label={praharLabel(number)}
                    onClick={() => onPrahar(chosen ? undefined : number)}
                    className={`rounded-md border px-1 py-2 text-sm whitespace-nowrap transition-colors max-sm:h-11 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none ${
                      chosen
                        ? 'border-marigold bg-marigold font-semibold text-ink'
                        : current
                          ? 'border-marigold/60 bg-card hover:bg-accent'
                          : 'border-border bg-card/70 hover:bg-accent sm:border-transparent sm:bg-transparent'
                    }`}
                  >
                    {from === 0 ? '12 am' : from === 12 ? '12 pm' : hourLabel(from)}
                  </button>
                )
              })}
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
