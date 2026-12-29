import { Link } from 'react-router-dom'
import { EmptyState } from '@/components/states'
import { Button } from '@/components/ui/button'

export default function NotFound() {
  return (
    <div className="mx-auto max-w-2xl px-4 py-20">
      <EmptyState
        title="There is no page here"
        hour={22}
        action={
          <Button asChild>
            <Link to="/">Browse sessions</Link>
          </Button>
        }
      >
        The link may be old, or the session may have been removed.
      </EmptyState>
    </div>
  )
}
