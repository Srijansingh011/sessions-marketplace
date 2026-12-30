import { Lock } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Field } from '@/components/field'
import { StarInput } from '@/components/stars'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/textarea'
import { formatDay, formatTime, priceLabel } from '@/lib/format'
import type { Booking } from '@/lib/types'
import { FavouriteButton } from './favourite-button'
import { useCatalog, useRemoveReview, useSaveAfterSession } from './queries'

/** The teacher's next sessions, or the whole catalog when there are none. */
function BookAnother({ booking, onClose }: { booking: Booking; onClose: () => void }) {
  const { creator } = booking.session
  const { data } = useCatalog({
    q: '',
    category: '',
    price: '',
    sort: 'soonest',
    page: 1,
    creator: creator.id,
  })
  const next = data?.results.filter((session) => session.seats_left > 0).slice(0, 3) ?? []
  return (
    <>
      {next.length > 0 && (
        <div>
          <h3 className="font-medium">Next with {creator.name}</h3>
          <ul className="mt-3 divide-y rounded-lg border">
            {next.map((session) => (
              <li key={session.id}>
                <Link
                  to={`/sessions/${session.id}`}
                  onClick={onClose}
                  className="flex items-center justify-between gap-4 p-3 hover:bg-secondary"
                >
                  <span>
                    <span className="block font-medium">{session.title}</span>
                    <span className="text-sm text-muted-foreground">
                      {formatDay(session.starts_at)}, {formatTime(session.starts_at)}
                    </span>
                  </span>
                  <span className="shrink-0 font-semibold">{priceLabel(session.price_paise)}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
      <DialogFooter>
        <Button variant="ghost" onClick={onClose}>
          Close
        </Button>
        <Button asChild>
          <Link to="/" onClick={onClose}>
            Browse all sessions
          </Link>
        </Button>
      </DialogFooter>
    </>
  )
}

function AfterSessionForm({ booking, onClose }: { booking: Booking; onClose: () => void }) {
  const save = useSaveAfterSession()
  const remove = useRemoveReview()
  const [rating, setRating] = useState(booking.review?.rating ?? 0)
  const [comment, setComment] = useState(booking.review?.comment ?? '')
  const [reflection, setReflection] = useState(booking.reflection)
  const needsRating = comment.trim() !== '' && rating === 0

  if (save.isSuccess) {
    return (
      <>
        <DialogHeader>
          <DialogTitle className="font-display text-2xl font-normal">Saved</DialogTitle>
          <DialogDescription>Ready for another one?</DialogDescription>
        </DialogHeader>
        <BookAnother booking={booking} onClose={onClose} />
      </>
    )
  }
  return (
    <form
      className="grid gap-6"
      onSubmit={(event) => {
        event.preventDefault()
        save.mutate({ booking, rating, comment: comment.trim(), reflection: reflection.trim() })
      }}
    >
      <DialogHeader>
        <DialogTitle className="font-display text-2xl font-normal">
          How was {booking.session.title}?
        </DialogTitle>
        <DialogDescription>
          {formatDay(booking.session.starts_at)} with {booking.session.creator.name}
        </DialogDescription>
      </DialogHeader>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <StarInput value={rating} onChange={setRating} />
        <FavouriteButton creator={booking.session.creator} />
      </div>
      <Field
        id="comment"
        label="Review"
        hint="Public, shown with your name and photo"
        error={needsRating ? 'Choose a star rating to post your review' : undefined}
      >
        {(props) => (
          <Textarea
            {...props}
            value={comment}
            maxLength={1000}
            rows={3}
            placeholder="What would you tell a friend about it?"
            onChange={(event) => setComment(event.target.value)}
          />
        )}
      </Field>
      <div className="rounded-lg border border-dashed p-4">
        <Field
          id="reflection"
          label="Personal reflection"
          hint="How do you feel? What stayed with you?"
        >
          {(props) => (
            <Textarea
              {...props}
              value={reflection}
              maxLength={5000}
              rows={4}
              onChange={(event) => setReflection(event.target.value)}
            />
          )}
        </Field>
        <p className="mt-2 flex items-center gap-2 text-sm text-marigold">
          <Lock className="size-4 shrink-0" aria-hidden="true" />
          Private. Only you can read this, not the teacher.
        </p>
      </div>
      <DialogFooter className="items-center">
        {booking.review && (
          <Button
            type="button"
            variant="ghost"
            className="max-sm:w-full sm:mr-auto"
            disabled={remove.isPending}
            onClick={() => remove.mutate(booking.id, { onSuccess: onClose })}
          >
            Remove review
          </Button>
        )}
        <Button
          type="submit"
          className="max-sm:w-full"
          disabled={
            save.isPending ||
            needsRating ||
            (rating === 0 && reflection.trim() === booking.reflection)
          }
        >
          {save.isPending ? 'Saving' : 'Save'}
        </Button>
      </DialogFooter>
    </form>
  )
}

export function AfterSessionDialog({
  booking,
  onClose,
}: {
  booking: Booking | null
  onClose: () => void
}) {
  return (
    <Dialog open={booking !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[92dvh] overflow-y-auto sm:max-w-lg">
        {booking && <AfterSessionForm key={booking.id} booking={booking} onClose={onClose} />}
      </DialogContent>
    </Dialog>
  )
}
