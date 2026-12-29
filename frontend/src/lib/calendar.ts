import type { Booking } from './types'

const stamp = (iso: string) => new Date(iso).toISOString().replace(/[-:]|\.\d{3}/g, '')

export function googleCalendarUrl({ session, meeting_url }: Booking) {
  const params = new URLSearchParams({
    action: 'TEMPLATE',
    text: session.title,
    dates: `${stamp(session.starts_at)}/${stamp(session.ends_at)}`,
    details: `With ${session.creator.name} on Prahar`,
    location: meeting_url,
  })
  return `https://calendar.google.com/calendar/render?${params}`
}

/** Saves an .ics file, which Apple Calendar and Outlook open. */
export function downloadCalendarFile({ id, session, meeting_url }: Booking) {
  const text = (value: string) =>
    value.replace(/[\\;,]/g, (match) => `\\${match}`).replace(/\r?\n/g, '\\n')
  const file = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//Prahar//Sessions//EN',
    'BEGIN:VEVENT',
    `UID:booking-${id}@prahar`,
    `DTSTAMP:${stamp(new Date().toISOString())}`,
    `DTSTART:${stamp(session.starts_at)}`,
    `DTEND:${stamp(session.ends_at)}`,
    `SUMMARY:${text(session.title)}`,
    `DESCRIPTION:${text(`With ${session.creator.name} on Prahar`)}`,
    ...(meeting_url ? [`LOCATION:${text(meeting_url)}`] : []),
    'END:VEVENT',
    'END:VCALENDAR',
    '',
  ].join('\r\n')
  const url = URL.createObjectURL(new Blob([file], { type: 'text/calendar' }))
  const link = Object.assign(document.createElement('a'), {
    href: url,
    download: `prahar-${id}.ics`,
  })
  link.click()
  URL.revokeObjectURL(url)
}
