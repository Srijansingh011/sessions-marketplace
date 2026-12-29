import { useState } from 'react'
import { Pager } from '@/components/states'
import { Stars } from '@/components/stars'
import { UserAvatar } from '@/components/user-avatar'
import { formatDay } from '@/lib/format'
import type { PublicUser } from '@/lib/types'
import { useCreatorReviews } from './queries'

/** Reviews belong to the teacher, because each session happens only once. */
export function CreatorReviews({ creator }: { creator: PublicUser }) {
  const [page, setPage] = useState(1)
  const { data } = useCreatorReviews(creator.id, page)
  if (!data?.summary.average) return null
  const { average, count } = data.summary
  return (
    <section aria-labelledby="reviews" className="mt-10 border-t pt-8">
      <h2 id="reviews" className="font-display text-2xl">
        What people say about {creator.name}
      </h2>
      <p className="mt-2 flex flex-wrap items-center gap-2">
        <Stars rating={average} />
        <span className="font-semibold tabular-nums">{average.toFixed(1)}</span>
        <span className="text-muted-foreground">
          from {count} {count === 1 ? 'review' : 'reviews'}
        </span>
      </p>
      <ul className="mt-6 space-y-6">
        {data.results.map((review) => (
          <li key={review.id} className="flex gap-4">
            <UserAvatar user={review.author} className="size-10" />
            <div className="min-w-0">
              <p className="flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="font-medium">{review.author.name}</span>
                <Stars rating={review.rating} className="size-3.5" />
              </p>
              <p className="text-sm text-muted-foreground">
                {review.session_title}, {formatDay(review.created_at)}
              </p>
              {review.comment && (
                <p className="mt-2 max-w-[60ch] break-words whitespace-pre-line">
                  {review.comment}
                </p>
              )}
            </div>
          </li>
        ))}
      </ul>
      <Pager page={page} count={count} onChange={setPage} />
    </section>
  )
}
