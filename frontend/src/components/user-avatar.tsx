import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'

export function UserAvatar({
  user,
  className,
}: {
  user: { name: string; avatar_url: string }
  className?: string
}) {
  const initials = user.name
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0]?.toUpperCase())
    .join('')
  return (
    <Avatar className={className}>
      <AvatarImage src={user.avatar_url || undefined} alt="" referrerPolicy="no-referrer" />
      <AvatarFallback className="bg-marigold font-semibold text-ink">{initials}</AvatarFallback>
    </Avatar>
  )
}
