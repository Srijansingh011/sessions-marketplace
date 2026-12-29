import { Star } from 'lucide-react'
import { useState } from 'react'

const VALUES = [1, 2, 3, 4, 5]
const LABELS = ['Poor', 'Fair', 'Good', 'Very good', 'Excellent']

const starClass = (on: boolean) => (on ? 'fill-marigold text-marigold' : 'text-muted-foreground')

export function Stars({ rating, className = 'size-4' }: { rating: number; className?: string }) {
  return (
    <span role="img" aria-label={`${rating} out of 5 stars`} className="inline-flex gap-0.5">
      {VALUES.map((value) => (
        <Star key={value} className={`${className} ${starClass(value <= Math.round(rating))}`} />
      ))}
    </span>
  )
}

/** Radio buttons underneath, so arrow keys and screen readers work as expected. */
export function StarInput({
  value,
  onChange,
}: {
  value: number
  onChange: (value: number) => void
}) {
  const [hovered, setHovered] = useState(0)
  const shown = hovered || value
  return (
    <fieldset className="flex items-center gap-3" onMouseLeave={() => setHovered(0)}>
      <legend className="sr-only">Your rating</legend>
      <div className="flex">
        {VALUES.map((star) => (
          <label
            key={star}
            onMouseEnter={() => setHovered(star)}
            className="cursor-pointer rounded-md p-1 transition-transform hover:scale-110 has-focus-visible:ring-2 has-focus-visible:ring-ring"
          >
            <input
              type="radio"
              name="rating"
              value={star}
              checked={value === star}
              onChange={() => onChange(star)}
              className="sr-only"
            />
            <span className="sr-only">
              {star} out of 5, {LABELS[star - 1]}
            </span>
            <Star aria-hidden="true" className={`size-7 ${starClass(star <= shown)}`} />
          </label>
        ))}
      </div>
      <span className="text-sm text-muted-foreground" aria-hidden="true">
        {shown ? LABELS[shown - 1] : 'Tap to rate'}
      </span>
    </fieldset>
  )
}
