import type { Category } from './types'

/**
 * Every picture slot in the app. Put the exported files in public/images/ and set the path,
 * for example hero: '/images/hero.webp'. An empty slot shows its built-in artwork.
 */
export const images: { hero: string; login: string; categories: Record<Category, string> } = {
  hero: '', // 2400 x 1200, keep the left half calm because text sits on it
  login: '', // 1200 x 1600
  // 1600 x 1000 each. Shown for sessions whose creator has not uploaded a cover.
  categories: {
    meditation: '',
    yoga: '',
    breathwork: '',
    sound: '',
    ayurveda: '',
    philosophy: '',
  },
}
