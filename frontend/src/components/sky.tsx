import { type ReactNode, useId } from 'react'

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

/** The sky at an hour of the day, with the sun (or moon) where it would be. */
export function Sky({
  hour,
  narrow = false,
}: {
  hour: number
  /** Keeps the sun inside a tall frame, which cuts off the sides */
  narrow?: boolean
}) {
  const id = useId()
  const [, top, horizon, orb] = SKIES.findLast(([from]) => hour >= from) ?? SKIES[0]
  // The sun is up from 5:00 to 20:00, and the moon crosses in the hours between.
  const daytime = hour >= 5 && hour < 20
  const progress = daytime ? (hour - 5) / 15 : ((hour + 4) % 24) / 9
  const angle = Math.PI * (1 - progress)
  const reach = narrow ? 74 : 140
  const x = 200 + Math.cos(angle) * reach
  const y = 190 - Math.sin(angle) * 125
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
      <path
        d={`M${200 - reach} 190a${reach} 125 0 0 1 ${reach * 2} 0`}
        fill="none"
        stroke="#fff"
        strokeOpacity=".35"
      />
      <circle cx={x} cy={y} r="34" fill={orb} opacity=".22" />
      <circle cx={x} cy={y} r="19" fill={orb} />
      <path d="M0 190h400v60H0z" fill={top} opacity=".55" />
      <path d="M0 190h400" stroke="#fff" strokeOpacity=".5" />
    </svg>
  )
}

/** The cusped arch of a jharokha window, cut out of whatever is inside. */
export function Arch({ children, className }: { children: ReactNode; className?: string }) {
  const id = useId()
  return (
    <div className={className} style={{ clipPath: `url(#${CSS.escape(id)})` }}>
      <svg className="absolute size-0" aria-hidden="true">
        <clipPath id={id} clipPathUnits="objectBoundingBox">
          <path d="M0 1V.36C0 .3.03.265.075.255.07.18.125.13.195.13.205.07.28.04.35.055.41.055.465.035.5 0 .535.035.59.055.65.055.72.04.795.07.805.13.875.13.93.18.925.255.97.265 1 .3 1 .36V1Z" />
        </clipPath>
      </svg>
      {children}
    </div>
  )
}
