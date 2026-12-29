import { useState } from 'react'
import { images } from '@/lib/images'
import type { Category } from '@/lib/types'

// Sky colours through the day: [first hour, top, horizon, sun or moon]
const SKIES: [number, string, string, string][] = [
  [0, '#0b2230', '#1f4a55', '#dfe8e2'],
  [5, '#3f5f74', '#f2b89b', '#ffe3b0'],
  [8, '#79b3ae', '#dfeadb', '#fff4d6'],
  [12, '#4f9c9a', '#cfe3cf', '#ffedb8'],
  [16, '#c98a4a', '#f7cf7d', '#fff0c4'],
  [18, '#5c2f56', '#e8794f', '#ffc55c'],
  [20, '#12303f', '#3b5566', '#e9e4cf'],
]

/** The sky at the hour a session starts, with the sun (or moon) where it would be. */
function SkyArt({ startsAt }: { startsAt: string }) {
  const date = new Date(startsAt)
  const hour = date.getHours() + date.getMinutes() / 60
  const [, top, horizon, orb] = SKIES.findLast(([from]) => hour >= from) ?? SKIES[0]
  // The sun is up from 5:00 to 20:00, and the moon crosses in the hours between.
  const daytime = hour >= 5 && hour < 20
  const progress = daytime ? (hour - 5) / 15 : ((hour + 4) % 24) / 9
  const angle = Math.PI * (1 - progress)
  const x = 200 + Math.cos(angle) * 140
  const y = 190 - Math.sin(angle) * 125
  const id = `sky-${top.slice(1)}`
  return (
    <svg
      viewBox="0 0 400 250"
      preserveAspectRatio="xMidYMid slice"
      className="size-full"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={top} />
          <stop offset="0.78" stopColor={horizon} />
        </linearGradient>
      </defs>
      <rect width="400" height="250" fill={`url(#${id})`} />
      <path d="M60 190a140 125 0 0 1 280 0" fill="none" stroke="#fff" strokeOpacity=".35" />
      <circle cx={x} cy={y} r="34" fill={orb} opacity=".22" />
      <circle cx={x} cy={y} r="19" fill={orb} />
      <path d="M0 190h400v60H0z" fill={top} opacity=".55" />
      <path d="M0 190h400" stroke="#fff" strokeOpacity=".5" />
    </svg>
  )
}

interface CoverProps {
  session: { cover_url: string; category: Category; starts_at: string }
  className?: string
}

/** Decorative: the title is always next to it, so the alt text stays empty. */
export function Cover({ session, className = '' }: CoverProps) {
  const src = session.cover_url || images.categories[session.category]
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
        <SkyArt startsAt={session.starts_at} />
      )}
    </div>
  )
}
