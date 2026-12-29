import { useRef } from 'react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'

const MAX_BYTES = 5 * 1024 * 1024

export function FileButton({
  children,
  disabled,
  onFile,
}: {
  children: string
  disabled?: boolean
  onFile: (file: File) => void
}) {
  const input = useRef<HTMLInputElement>(null)
  return (
    <>
      <input
        ref={input}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        className="hidden"
        aria-label={children}
        onChange={(event) => {
          const file = event.target.files?.[0]
          event.target.value = '' // lets the same file be picked again after an error
          if (!file) return
          if (file.size > MAX_BYTES) toast.error('Images can be at most 5 MB.')
          else onFile(file)
        }}
      />
      <Button
        type="button"
        variant="outline"
        disabled={disabled}
        onClick={() => input.current?.click()}
      >
        {children}
      </Button>
    </>
  )
}
