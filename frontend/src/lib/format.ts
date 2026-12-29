import type { Category, Interest } from './types'

export const CATEGORIES: Record<Category, string> = {
  meditation: 'Meditation',
  yoga: 'Yoga',
  breathwork: 'Breathwork',
  sound: 'Sound healing',
  ayurveda: 'Ayurveda',
  philosophy: 'Philosophy',
}

export const INTERESTS: Record<Interest, string> = {
  meditation: 'Meditation',
  yoga: 'Yoga',
  stress: 'Stress management',
  sleep: 'Better sleep',
  mental_wellness: 'Mental wellness',
  spiritual: 'Spiritual growth',
  fitness: 'Fitness',
}

export function formatPrice(paise: number) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: paise % 100 ? 2 : 0,
  }).format(paise / 100)
}

export const priceLabel = (paise: number) => (paise === 0 ? 'Free' : formatPrice(paise))

/** 45 becomes "45 min", 330 becomes "5 hr 30 min". */
export function formatLength(minutes: number) {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return [hours && `${hours} hr`, (rest || !hours) && `${rest} min`].filter(Boolean).join(' ')
}

export const formatDay = (iso: string) =>
  new Date(iso).toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })

export const formatTime = (iso: string) =>
  new Date(iso).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })

export const timeZoneName = () =>
  new Intl.DateTimeFormat('en-IN', { timeZoneName: 'short' })
    .formatToParts()
    .find((part) => part.type === 'timeZoneName')?.value ?? ''

/** ISO string to the local value that <input type="datetime-local"> expects. */
export function toLocalInput(iso: string) {
  const date = new Date(iso)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
}
