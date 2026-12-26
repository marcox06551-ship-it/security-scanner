import type { ReactNode } from 'react'
import { AlertTriangle, Loader2 } from 'lucide-react'
import { cn } from '../../lib/utils'

/** Inline error banner with an optional retry action. */
export function ErrorState({
  title = 'Something went wrong',
  message,
  onRetry,
  className,
}: {
  title?: string
  message: string
  onRetry?: () => void
  className?: string
}) {
  return (
    <div
      role="alert"
      className={cn(
        'flex flex-col gap-2 rounded-xl border border-brand-500/30 bg-brand-500/[0.06] p-5 text-sm text-brand-100 sm:flex-row sm:items-center sm:justify-between',
        className,
      )}
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-brand-400" aria-hidden />
        <div>
          <p className="font-semibold text-white">{title}</p>
          <p className="mt-0.5 text-xs text-[#A1A1AA]">{message}</p>
        </div>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="shrink-0 self-start rounded-lg bg-white/[0.06] px-3 py-1.5 text-xs font-semibold text-white ring-1 ring-white/10 transition-colors hover:bg-white/10 sm:self-auto"
        >
          Try again
        </button>
      )}
    </div>
  )
}

/** Small centered loading spinner with an accessible label. */
export function LoadingState({ label = 'Loading…', className }: { label?: string; className?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={cn('grid place-items-center py-10', className)}
    >
      <Loader2 className="h-6 w-6 animate-spin text-brand-400" aria-hidden />
      <span className="sr-only">{label}</span>
    </div>
  )
}

/** Empty state card with icon, message and optional action. */
export function EmptyState({
  icon,
  title,
  description,
  action,
  className,
}: {
  icon?: ReactNode
  title: string
  description: string
  action?: ReactNode
  className?: string
}) {
  return (
    <div className={cn('flex flex-col items-center px-6 py-12 text-center', className)}>
      {icon && (
        <span className="mb-4 grid h-12 w-12 place-items-center rounded-xl bg-brand-500/10 text-brand-400 ring-1 ring-brand-500/30">
          {icon}
        </span>
      )}
      <p className="font-display text-base font-semibold text-white">{title}</p>
      <p className="mt-1 max-w-sm text-sm text-[#A1A1AA]">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}
