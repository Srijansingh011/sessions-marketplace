import type { Category } from './types'

/** photos('yoga', 2) is yoga-1.webp and yoga-2.webp. */
const photos = (name: Category, count: number) =>
  Array.from({ length: count }, (_, index) => `/images/${name}-${index + 1}.webp`)

/**
 * Every picture slot in the app. Put the exported files in public/images/ and set the path.
 * The photos are licensed and stay out of Git. A missing one shows its built-in artwork.
 */
export const images: {
  hero: string
  login: string
  teach: string
  categories: Record<Category, string[]>
} = {
  hero: '/images/hero.webp', // 2000 x 1100, fills the opening screen behind the crystal ball
  login: '/images/login.webp', // 1200 x 1320, cut to the arch on the sign-in page
  teach: '/images/teach.webp', // 2000 x 800, behind "Do you teach?"
  // 1600 x 1000 each. Shown for sessions whose creator has not uploaded a cover.
  // Sessions in a category take turns through its list, so add as many as you like.
  categories: {
    meditation: photos('meditation', 4),
    yoga: photos('yoga', 3),
    breathwork: photos('breathwork', 3),
    sound: photos('sound', 2),
    ayurveda: photos('ayurveda', 3),
    philosophy: photos('philosophy', 3),
  },
}

/** A session always gets the same picture from its category's list. */
export function categoryImage(category: Category, sessionId = 0) {
  const list = images.categories[category]
  return list[sessionId % list.length] ?? ''
}
