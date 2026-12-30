import { Link } from 'react-router-dom'
import Grainient from '@/components/reactbits/Grainient'
import { Reveal } from '@/components/reveal'
import { Photo } from '@/components/photo'
import { Button } from '@/components/ui/button'
import { images } from '@/lib/images'
import { useAuth } from './auth'

const STEPS = [
  ['Pick your hour', 'Choose a practice and a time of day that you can keep to yourself.'],
  ['Book a seat', 'Groups are small. If one is full, join the waitlist and we hold your place.'],
  ['Join from home', 'Open the link on your ticket. Afterwards, write down what stayed with you.'],
]

export function HowItWorks() {
  return (
    <section aria-labelledby="how" className="mx-auto max-w-6xl px-4 pt-24 sm:px-6">
      <h2 id="how" className="font-display text-4xl">
        Three steps to a quieter day
      </h2>
      <ol className="mt-8 grid gap-8 md:grid-cols-3">
        {STEPS.map(([title, text], index) => (
          <li key={title}>
            <Reveal index={index} className="border-t border-marigold/50 pt-5">
              <span className="font-display text-3xl text-marigold" aria-hidden="true">
                {index + 1}
              </span>
              <h3 className="mt-2 font-display text-2xl">{title}</h3>
              <p className="mt-2 max-w-[38ch] text-muted-foreground">{text}</p>
            </Reveal>
          </li>
        ))}
      </ol>
    </section>
  )
}

export function TeachBand() {
  const { user } = useAuth()
  const to = !user
    ? '/login'
    : user.role === 'creator'
      ? '/creator/sessions/new'
      : '/dashboard?tab=profile'
  return (
    <section
      aria-labelledby="teach"
      className="relative isolate mx-4 mt-24 max-w-[69rem] overflow-hidden rounded-2xl bg-ink text-mist sm:mx-6 xl:mx-auto"
    >
      <div className="absolute inset-0 -z-10" aria-hidden="true">
        <Photo
          src={images.teach}
          className="size-full object-cover object-[50%_18%]"
          fallback={
            <Grainient colors={['#1d4a47', '#24605a', '#10302f']} speed={0.25} dpr={1} />
          }
        />
        <div className="absolute inset-0 bg-gradient-to-r from-ink via-ink/80 to-ink/25" />
      </div>
      <div className="flex flex-wrap items-center justify-between gap-8 px-6 py-12 sm:px-12 sm:py-16">
        <div>
          <h2 id="teach" className="font-display text-4xl">
            Do you teach?
          </h2>
          <p className="mt-3 max-w-md text-lg text-mist/85">
            Set your own times, price and group size. We take care of seats, payments and the
            waitlist.
          </p>
        </div>
        <Button
          asChild
          size="lg"
          className="h-12 bg-mist px-6 text-base text-ink hover:bg-white max-sm:w-full"
        >
          <Link to={to}>{user?.role === 'creator' ? 'Create a session' : 'Become a teacher'}</Link>
        </Button>
      </div>
    </section>
  )
}
