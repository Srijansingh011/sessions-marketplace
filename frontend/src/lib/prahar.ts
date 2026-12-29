/** The day as eight watches of three hours, the first one starting at 6 am. */
export const PRAHARS = Array.from({ length: 8 }, (_, index) => {
  const from = (6 + index * 3) % 24
  return { number: index + 1, from, middle: (from + 1.5) % 24 }
})

export const praharAt = (date: Date) => Math.floor(((date.getHours() + 18) % 24) / 3) + 1

/** 6 becomes "6 am", 0 becomes "midnight". */
export function hourLabel(hour: number) {
  if (hour === 0) return 'midnight'
  if (hour === 12) return 'noon'
  return hour < 12 ? `${hour} am` : `${hour - 12} pm`
}

export function praharLabel(number: number) {
  const { from } = PRAHARS[number - 1]
  return `${hourLabel(from)} to ${hourLabel((from + 3) % 24)}`
}

export const timeZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone
