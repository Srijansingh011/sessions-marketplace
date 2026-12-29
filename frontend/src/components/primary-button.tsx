import SpecularButton, { type SpecularButtonProps } from '@/components/reactbits/SpecularButton'

/**
 * The marigold call to action. Each one owns a WebGL canvas and browsers cap those,
 * so keep it to one or two per page and use ui/button elsewhere.
 */
export function PrimaryButton({ className = '', ...props }: SpecularButtonProps) {
  return (
    <SpecularButton
      size="md"
      radius={10}
      tint="#f0a01e"
      tintOpacity={1}
      textColor="#10302f"
      baseColor="#c67c08"
      lineColor="#fff6df"
      {...props}
      className={`font-semibold disabled:cursor-not-allowed disabled:opacity-60 ${className}`}
    />
  )
}
