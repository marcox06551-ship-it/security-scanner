import * as React from 'react'
import { cn } from '../../lib/utils'

const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, type, ...props }, ref) => (
    <input
      type={type}
      ref={ref}
      className={cn(
        'flex h-10 w-full rounded-lg border border-white/10 bg-black/30 px-3.5 py-2 text-sm text-white outline-none transition-colors placeholder:text-zinc-500 focus:border-brand-500/60 disabled:cursor-not-allowed disabled:opacity-50 aria-[invalid=true]:border-brand-500/70',
        className,
      )}
      {...props}
    />
  ),
)
Input.displayName = 'Input'

export { Input }
