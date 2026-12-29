import { useState } from 'react'
import { Sky } from '@/components/sky'
import { categoryImage } from '@/lib/images'
import type { Category } from '@/lib/types'

interface CoverProps {
  session: { id?: number; cover_url: string; category: Category; starts_at: string }
  className?: string
}

/** Decorative: the title is always next to it, so the alt text stays empty. */
export function Cover({ session, className = '' }: CoverProps) {
  const src = session.cover_url || categoryImage(session.category, session.id)
  const startsAt = new Date(session.starts_at)
  const [failed, setFailed] = useState('')
  return (
    <div className={`overflow-hidden bg-muted ${className}`}>
      {src && src !== failed ? (
        <img
          src={src}
          alt=""
          loading="lazy"
          className="size-full object-cover"
          onError={() => setFailed(src)}
        />
      ) : (
        <Sky hour={startsAt.getHours() + startsAt.getMinutes() / 60} />
      )}
    </div>
  )
}
