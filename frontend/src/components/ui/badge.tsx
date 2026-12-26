import * as React from 'react'
import { cva } from 'class-variance-authority'
import type { VariantProps } from 'class-variance-authority'
import { cn } from '../../lib/utils'

const badgeVariants = cva(
  'inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ring-1 ring-inset',
  {
    variants: {
      variant: {
        default: 'bg-brand-500/10 text-brand-300 ring-brand-500/30',
        secondary: 'bg-white/5 text-zinc-300 ring-white/10',
        outline: 'text-zinc-300 ring-white/15',
        success: 'bg-emerald-500/10 text-emerald-300 ring-emerald-500/30',
      },
    },
    defaultVariants: { variant: 'default' },
  },
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />
}

export { Badge, badgeVariants }
