import type { FormEvent, ReactNode } from 'react'
import { motion } from 'motion/react'
import { Loader2 } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

/** Error message shown inside auth forms (null = hidden). */
type SubmissionError = string | null

interface AuthShellProps {
  icon: LucideIcon
  title: string
  subtitle: string
  children: ReactNode
  footer: ReactNode
}

/** Centered premium card layout for the login/registration pages. */
export function AuthShell({ icon: Icon, title, subtitle, children, footer }: AuthShellProps) {
  return (
    <div className="hero-grid grid min-h-[calc(100vh-4rem)] place-items-center px-4 py-12">
      <motion.div
        className="w-full max-w-md"
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, ease: 'easeOut' }}
      >
        <div className="card p-8">
          <div className="mb-6 text-center">
            <span className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-xl bg-brand-500/15 ring-1 ring-brand-500/40">
              <Icon className="h-6 w-6 text-brand-400" aria-hidden />
            </span>
            <h1 className="font-display text-xl font-bold text-white">{title}</h1>
            <p className="mt-1 text-sm text-[#A1A1AA]">{subtitle}</p>
          </div>
          {children}
          {footer}
        </div>
      </motion.div>
    </div>
  )
}

interface AuthFieldProps {
  id: string
  label: string
  icon: LucideIcon
  type: 'email' | 'password' | 'text'
  value: string
  onChange: (value: string) => void
  placeholder: string
  autoComplete: string
  required?: boolean
  /** Small hint rendered right of the label (e.g. "(optional)"). */
  labelHint?: string
  maxLength?: number
}

/** Labelled icon input used for name/email/password on the auth pages. */
export function AuthField({
  id,
  label,
  icon: Icon,
  type,
  value,
  onChange,
  placeholder,
  autoComplete,
  required = false,
  labelHint,
  maxLength,
}: AuthFieldProps) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-zinc-100">
        {label} {labelHint && <span className="font-normal text-zinc-500">{labelHint}</span>}
      </label>
      <div className="flex items-center gap-2.5 rounded-xl border border-white/10 bg-black/30 px-3.5 focus-within:border-brand-500/60">
        <Icon className="h-4 w-4 shrink-0 text-zinc-400" aria-hidden />
        <input
          id={id}
          type={type}
          required={required}
          autoComplete={autoComplete}
          maxLength={maxLength}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          className="w-full bg-transparent py-2.5 text-sm text-white outline-none placeholder:text-zinc-500"
          placeholder={placeholder}
        />
      </div>
    </div>
  )
}

export function AuthError({ error }: { error: SubmissionError }) {
  if (!error) return null
  return (
    <p
      className="rounded-lg border border-brand-500/30 bg-brand-500/10 px-3.5 py-2.5 text-sm text-brand-200"
      role="alert"
    >
      {error}
    </p>
  )
}

interface AuthSubmitButtonProps {
  pending: boolean
  pendingLabel: string
  label: string
  icon: LucideIcon
}

export function AuthSubmitButton({ pending, pendingLabel, label, icon: Icon }: AuthSubmitButtonProps) {
  return (
    <button
      type="submit"
      disabled={pending}
      className="font-display inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-500 py-3 text-sm font-semibold text-surface-950 transition-colors hover:bg-brand-400 disabled:opacity-60"
    >
      {pending ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : <Icon className="h-4 w-4" aria-hidden />}
      {pending ? pendingLabel : label}
    </button>
  )
}

/** Shared submit pipeline for the auth pages: guard → submit → navigate → error. */
export async function runAuthSubmit(options: {
  event: FormEvent
  submitting: boolean
  setSubmitting: (value: boolean) => void
  setError: (error: SubmissionError) => void
  validate?: () => boolean
  action: () => Promise<void>
  fallbackError: string
}): Promise<void> {
  const { event, submitting, setSubmitting, setError, validate, action, fallbackError } = options
  event.preventDefault()
  if (submitting) return
  if (validate && !validate()) return
  setSubmitting(true)
  setError(null)
  try {
    await action()
  } catch (err) {
    setError(err instanceof Error ? err.message : fallbackError)
  } finally {
    setSubmitting(false)
  }
}
