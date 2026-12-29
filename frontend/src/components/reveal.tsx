import type { ReactNode } from 'react'
import AnimatedContent from '@/components/reactbits/AnimatedContent'

/** Fades content up as it scrolls into view. `index` staggers items in a row. */
export function Reveal({
  children,
  index = 0,
  className,
}: {
  children: ReactNode
  index?: number
  className?: string
}) {
  return (
    <AnimatedContent
      className={className}
      distance={36}
      duration={0.7}
      blur={6}
      threshold={0.05}
      delay={(index % 6) * 0.07}
    >
      {children}
    </AnimatedContent>
  )
}
