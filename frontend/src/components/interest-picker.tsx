import { Check, Plus } from 'lucide-react'
import { INTERESTS } from '@/lib/format'
import type { Interest } from '@/lib/types'

const OPTIONS = Object.entries(INTERESTS) as [Interest, string][]

/** Toggle chips; any number can be on. */
export function InterestPicker({
  value,
  onChange,
}: {
  value: Interest[]
  onChange: (next: Interest[]) => void
}) {
  return (
    <div role="group" aria-label="Interests" className="flex flex-wrap gap-2.5">
      {OPTIONS.map(([key, label]) => {
        const on = value.includes(key)
        const Icon = on ? Check : Plus
        return (
          <button
            key={key}
            type="button"
            aria-pressed={on}
            onClick={() => onChange(on ? value.filter((item) => item !== key) : [...value, key])}
            className={`inline-flex h-10 items-center gap-2 rounded-full border px-4 text-sm font-medium transition-[background-color,border-color,color,scale] duration-200 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none active:scale-95 ${
              on
                ? 'border-marigold bg-marigold text-ink'
                : 'border-input bg-card hover:border-marigold/70'
            }`}
          >
            <Icon className="size-4" aria-hidden="true" />
            {label}
          </button>
        )
      })}
    </div>
  )
}
