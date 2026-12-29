import { Component, type ReactNode } from 'react'
import { Button } from '@/components/ui/button'

/** Last resort: shows a way out instead of a blank page if rendering ever throws. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <main role="alert" className="grid min-h-dvh place-content-center gap-4 p-6 text-center">
        <h1 className="font-display text-3xl">This page stopped working</h1>
        <p className="text-muted-foreground">Reloading usually fixes it.</p>
        <Button className="mx-auto" onClick={() => window.location.reload()}>
          Reload
        </Button>
      </main>
    )
  }
}
