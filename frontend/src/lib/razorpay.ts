import type { Checkout, Me } from './types'

export interface RazorpaySuccess {
  razorpay_order_id: string
  razorpay_payment_id: string
  razorpay_signature: string
}

declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => { open: () => void }
  }
}

let script: Promise<void> | null = null

function loadScript() {
  script ??= new Promise<void>((resolve, reject) => {
    const tag = document.createElement('script')
    tag.src = 'https://checkout.razorpay.com/v1/checkout.js'
    tag.onload = () => resolve()
    tag.onerror = () => {
      script = null
      tag.remove()
      reject(new Error('Razorpay could not load. Check your connection or ad blocker.'))
    }
    document.head.append(tag)
  })
  return script
}

/** Opens Razorpay Checkout. Resolves to null when the buyer closes it without paying. */
export async function openCheckout(checkout: Checkout, user: Me): Promise<RazorpaySuccess | null> {
  await loadScript()
  const { Razorpay } = window
  if (!Razorpay) throw new Error('Razorpay could not load. Please try again.')
  return new Promise((resolve) => {
    new Razorpay({
      key: checkout.key_id,
      order_id: checkout.order_id,
      amount: checkout.amount,
      currency: checkout.currency,
      name: 'Prahar',
      description: checkout.description,
      timeout: checkout.timeout,
      prefill: { name: user.name, email: user.email },
      theme: { color: '#10302f' },
      handler: (response: RazorpaySuccess) => resolve(response),
      modal: { ondismiss: () => resolve(null) },
    }).open()
  })
}
