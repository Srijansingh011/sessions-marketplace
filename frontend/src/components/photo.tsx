import { type ReactNode, useState } from 'react'

/** A decorative picture that shows its fallback when the file is not there. */
export function Photo({
  src,
  className,
  fallback = null,
}: {
  src: string
  className?: string
  fallback?: ReactNode
}) {
  const [failed, setFailed] = useState(false)
  if (!src || failed) return fallback
  return <img src={src} alt="" className={className} onError={() => setFailed(true)} />
}
