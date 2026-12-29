import { useState } from 'react'
import { InterestPicker } from '@/components/interest-picker'
import { Reveal } from '@/components/reveal'
import { SessionCard } from '@/components/session-card'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Skeleton } from '@/components/ui/skeleton'
import type { Me } from '@/lib/types'
import { useAuth } from './auth'
import { useProfile, useRecommendations } from './queries'

/** Asks what someone is looking for. Opens by itself once, right after the first sign-in. */
function InterestsDialog({
  user,
  open,
  onClose,
}: {
  user: Me
  open: boolean
  onClose: () => void
}) {
  const { update } = useProfile()
  const [picked, setPicked] = useState(user.interests ?? [])
  const save = (interests: typeof picked) => update.mutate({ interests }, { onSuccess: onClose })
  // Closing without an answer still counts as one, so they aren't asked on every visit.
  const dismiss = () => {
    onClose()
    if (user.interests === null) update.mutate({ interests: [] })
  }
  return (
    <Dialog open={open} onOpenChange={(next) => !next && dismiss()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl font-normal">
            What brings you here?
          </DialogTitle>
          <DialogDescription>
            Pick as many as you like. We use them to suggest sessions, and only you can see them.
          </DialogDescription>
        </DialogHeader>
        <div className="py-2">
          <InterestPicker value={picked} onChange={setPicked} />
        </div>
        <DialogFooter>
          <Button variant="ghost" onClick={dismiss}>
            {user.interests === null ? 'Skip for now' : 'Go back'}
          </Button>
          <Button
            disabled={update.isPending || (user.interests === null && picked.length === 0)}
            onClick={() => save(picked)}
          >
            {update.isPending ? 'Saving' : 'Show my sessions'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function Recommended({ user }: { user: Me }) {
  const { data, error, isPending } = useRecommendations(user)
  const [editing, setEditing] = useState(user.interests === null)
  const chosen = (user.interests?.length ?? 0) > 0
  // Extra content on the page: if it can't load, the full catalog below still works.
  if (error) return null
  return (
    <section
      aria-labelledby="recommended"
      className="mx-auto max-w-6xl px-4 pt-14 sm:px-6"
      aria-busy={isPending}
    >
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <h2 id="recommended" className="font-display text-3xl">
          Recommended for you
        </h2>
        <Button variant="outline" size="sm" onClick={() => setEditing(true)}>
          {chosen ? 'Change interests' : 'Choose interests'}
        </Button>
      </div>
      {isPending ? (
        <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }, (_, index) => (
            <Skeleton key={index} className="h-96 rounded-xl" />
          ))}
        </div>
      ) : data.length === 0 ? (
        <p className="mt-3 text-muted-foreground">
          {chosen
            ? 'Nothing upcoming matches your interests yet. New sessions will show up here.'
            : 'Tell us what you are looking for and we will suggest sessions that fit.'}
        </p>
      ) : (
        <ul className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {data.map(({ session, reason }, index) => (
            <li key={session.id}>
              <Reveal className="h-full" index={index}>
                <SessionCard session={session} reason={reason} />
              </Reveal>
            </li>
          ))}
        </ul>
      )}
      {editing && <InterestsDialog user={user} open onClose={() => setEditing(false)} />}
    </section>
  )
}

/** Shown to signed-in people only. */
export function Recommendations() {
  const { user } = useAuth()
  return user && <Recommended key={user.id} user={user} />
}
