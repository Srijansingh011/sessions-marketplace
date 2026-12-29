import { Heart } from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import type { PublicUser } from '@/lib/types'
import { useAuth } from './auth'
import { useFavourites, useToggleFavourite } from './queries'

export function FavouriteButton({
  creator,
  compact = false,
}: {
  creator: PublicUser
  /** Heart only, for narrow lists */
  compact?: boolean
}) {
  const { user } = useAuth()
  const { data } = useFavourites()
  const toggle = useToggleFavourite()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  if (user?.id === creator.id) return null
  const saved = data?.some((favourite) => favourite.id === creator.id) ?? false
  return (
    <Button
      type="button"
      variant="outline"
      size={compact ? 'icon' : 'sm'}
      aria-label={compact ? `Favourite teacher: ${creator.name}` : undefined}
      aria-pressed={saved}
      disabled={toggle.isPending}
      onClick={() => {
        if (!user) return navigate('/login', { state: { from: pathname } })
        toggle.mutate({ creatorId: creator.id, save: !saved })
      }}
    >
      <Heart aria-hidden="true" className={saved ? 'fill-rani text-rani' : ''} />
      {!compact && (saved ? 'Favourite teacher' : 'Save teacher')}
    </Button>
  )
}
