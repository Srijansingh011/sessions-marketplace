import type { ReactNode } from 'react'

const ISSUES = 'https://github.com/Srijansingh011/sessions-marketplace/issues'

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-3">
      <h2 className="font-display text-xl">{title}</h2>
      <div className="space-y-3 text-muted-foreground [&_ul]:list-disc [&_ul]:space-y-2 [&_ul]:pl-5">
        {children}
      </div>
    </section>
  )
}

export default function Privacy() {
  return (
    <article className="mx-auto max-w-2xl space-y-10 px-4 py-12 leading-relaxed sm:px-6">
      <header className="space-y-3">
        <h1 className="font-display text-3xl sm:text-4xl">Privacy policy</h1>
        <p className="text-sm text-muted-foreground">Last updated 30 December 2026</p>
        <p>
          Prahar is a student project that shows how a marketplace for live wellness sessions can
          work. This page says what it stores about you and why.
        </p>
      </header>

      <Section title="What we store">
        <ul>
          <li>
            <strong className="text-foreground">When you sign in with Google or GitHub:</strong> your
            name, email address, profile picture and the account ID they give us. We never see your
            password, and we don&rsquo;t keep access to your Google or GitHub account.
          </li>
          <li>
            <strong className="text-foreground">What you add:</strong> your bio, interests, photos,
            favourite teachers, bookings, waitlist places, reviews and reflections, and any sessions
            you teach.
          </li>
          <li>
            <strong className="text-foreground">Payments:</strong> the amount, status and reference
            numbers. Razorpay handles the payment itself and receives your name and email. Card and
            UPI details never reach us.
          </li>
        </ul>
      </Section>

      <Section title="How we use it">
        <p>
          Only to run Prahar: to sign you in, book seats, handle payments and refunds, send you
          notifications and suggest sessions. We don&rsquo;t sell your data, show adverts or track
          you across other sites.
        </p>
      </Section>

      <Section title="Who can see it">
        <ul>
          <li>
            Teachers see the name, picture and bio of people who book their sessions, but not their
            email address.
          </li>
          <li>
            Reviews are public, with your name, picture and bio. So are teachers&rsquo; names,
            pictures and bios.
          </li>
          <li>The app never shows your reflections to anyone but you.</li>
          <li>
            Vercel, Render and Supabase host the site and its data for us, on servers that may be
            outside your country. Like any web host, they may log technical details such as your IP
            address.
          </li>
        </ul>
      </Section>

      <Section title="Cookies">
        <p>
          We use cookies only for signing in, and your browser remembers that you are signed in.
          There are no advertising or analytics cookies. Razorpay may set its own when you pay.
        </p>
      </Section>

      <Section title="Seeing or deleting your data">
        <p>
          We keep your data while Prahar is online or until you ask us to delete it. To ask for a copy
          or for deletion, open a request on{' '}
          <a href={ISSUES} className="text-foreground underline underline-offset-4">
            our GitHub page
          </a>
          . Requests there are public, so please don&rsquo;t include private details.
        </p>
        <p>The demo accounts are shared by everyone, so please don&rsquo;t put anything private in them.</p>
      </Section>
    </article>
  )
}
