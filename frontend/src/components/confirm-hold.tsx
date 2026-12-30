import type { ReactNode } from 'react'
import HoldButton from '@/components/reactbits/HoldButton'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

/** Confirms something that can't be undone; the button must be held down to fire. */
export function ConfirmHold({
  open,
  title,
  children,
  action,
  busy,
  onConfirm,
  onClose,
}: {
  open: boolean
  title: string
  children: ReactNode
  action: string
  busy: boolean
  onConfirm: () => void
  onClose: () => void
}) {
  return (
    <Dialog open={open} onOpenChange={(next) => !next && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="font-display text-2xl font-normal">{title}</DialogTitle>
          <DialogDescription>{children}</DialogDescription>
        </DialogHeader>
        <DialogFooter className="items-center">
          <Button variant="ghost" className="max-sm:w-full" onClick={onClose}>
            Go back
          </Button>
          <HoldButton
            size="sm"
            className="max-sm:min-h-11 max-sm:w-full"
            radius={9}
            holdTime={1100}
            fillColor="#b42336"
            backgroundColor="#264947"
            doneLabel="Working"
            disabled={busy}
            onHold={onConfirm}
          >
            Hold to {action}
          </HoldButton>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
