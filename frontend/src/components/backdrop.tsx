import { lazy, Suspense } from 'react'
import { useLocation } from 'react-router-dom'

// Loaded after the page itself, so the animation never delays the content.
const Aurora = lazy(() => import('@/components/reactbits/Aurora'))

/** The site-wide animated background: full strength on the home page, dimmer elsewhere. */
export function Backdrop() {
  const home = useLocation().pathname === '/'
  return (
    <div
      aria-hidden="true"
      className={`fixed inset-0 -z-10 transition-opacity duration-700 ${home ? 'opacity-100' : 'opacity-35'}`}
    >
      <Suspense fallback={null}>
        <Aurora
          colorStops={['#1d8a7c', '#f0a01e', '#b3245e']}
          height={0.6}
          amplitude={1.1}
          brightness={1.5}
          glow={1}
          speed={0.6}
          dpr={1}
        />
      </Suspense>
    </div>
  )
}
