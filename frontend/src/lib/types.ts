export type Role = 'user' | 'creator'

export interface PublicUser {
  id: number
  name: string
  bio: string
  avatar_url: string
}

export type Interest =
  'meditation' | 'yoga' | 'stress' | 'sleep' | 'mental_wellness' | 'spiritual' | 'fitness'

export interface Me extends PublicUser {
  email: string
  role: Role
  /** null until they have been asked */
  interests: Interest[] | null
  created_at: string
}

export type Category = 'meditation' | 'yoga' | 'breathwork' | 'sound' | 'ayurveda' | 'philosophy'
export type SessionStatus = 'draft' | 'published' | 'cancelled'

export interface Session {
  id: number
  title: string
  summary: string
  description: string
  category: Category
  cover_url: string
  starts_at: string
  ends_at: string
  duration_minutes: number
  capacity: number
  seats_left: number
  price_paise: number
  status: SessionStatus
  creator: PublicUser
}

export interface Recommendation {
  reason: string
  session: Session
}

export interface CreatorSession extends Session {
  meeting_url: string
  seats_taken: number
  waitlist_size: number
}

export interface SessionInput {
  title: string
  summary: string
  description: string
  category: Category
  starts_at: string
  duration_minutes: number
  capacity: number
  price_paise: number
  meeting_url: string
  status: 'draft' | 'published'
}

export type BookingStatus = 'pending' | 'confirmed' | 'cancelled' | 'expired'

export interface Booking {
  id: number
  status: BookingStatus
  amount_paise: number
  hold_expires_at: string | null
  created_at: string
  meeting_url: string
  refund_status: 'refund_pending' | 'refunded' | null
  /** They had a seat and the session has finished */
  completed: boolean
  review: { rating: number; comment: string } | null
  /** Private: the API only sends it to the person who wrote it */
  reflection: string
  session: Pick<
    Session,
    | 'id'
    | 'title'
    | 'category'
    | 'cover_url'
    | 'starts_at'
    | 'ends_at'
    | 'duration_minutes'
    | 'status'
    | 'creator'
  >
}

export interface WaitlistEntry {
  id: number
  status: 'waiting' | 'offered'
  position: number
  offer_expires_at: string | null
  price_paise: number
  session: Booking['session']
}

export interface Notification {
  id: number
  kind: 'seat_offered' | 'offer_missed' | 'session_finished' | 'session_cancelled'
  title: string
  body: string
  session_id: number | null
  read_at: string | null
  created_at: string
}

export interface Review {
  id: number
  rating: number
  comment: string
  created_at: string
  author: PublicUser
  session_title: string
}

export interface Favourite extends PublicUser {
  upcoming_sessions: number
}

interface JourneyTotals {
  sessions: number
  minutes: number
  teachers: number
}

export interface Journey extends JourneyTotals {
  by_category: { category: Category; sessions: number; minutes: number }[]
  activity: Booking[]
  all_time: JourneyTotals
}

export interface CreatorBooking {
  id: number
  status: BookingStatus
  amount_paise: number
  created_at: string
  guest: PublicUser
  session: { id: number; title: string; starts_at: string }
}

export interface Overview {
  bookings: number
  guests: number
  revenue_paise: number
  upcoming_sessions: number
}

export interface Page<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface Checkout {
  key_id: string
  order_id: string
  amount: number
  currency: string
  description: string
  timeout: number
}
