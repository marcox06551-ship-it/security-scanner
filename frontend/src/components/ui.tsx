import type { LucideIcon } from 'lucide-react'

interface IconBadgeProps {
  icon: LucideIcon
  /** Tailwind classes for the icon glyph, e.g. "h-5 w-5 text-brand-400". */
  iconClassName?: string
  /** Tailwind classes for the tile itself, overriding the default ghost style. */
  className?: string
}

/** Rounded icon tile used across cards and panels. */
export function IconBadge({ icon: Icon, iconClassName = 'h-5 w-5 text-brand-400', className = 'h-10 w-10 bg-brand-500/10 ring-1 ring-brand-500/30' }: IconBadgeProps) {
  return (
    <span className={`grid shrink-0 place-items-center rounded-lg ${className}`}>
      <Icon className={iconClassName} aria-hidden />
    </span>
  )
}

interface StatCardProps {
  icon: LucideIcon
  badgeClassName?: string
  iconClassName?: string
  label: string
  value: string
  /** Tailwind text color class applied to the value; falls back to plain white. */
  valueClassName?: string
}

/** Icon + label + value stat tile (Dashboard, Profile). */
export function StatCard({ icon, badgeClassName = 'bg-brand-500/10 ring-1 ring-brand-500/30', iconClassName = 'h-5 w-5 text-brand-400', label, value, valueClassName = 'text-white' }: StatCardProps) {
  return (
    <article className="card flex items-center gap-4 p-5">
      <IconBadge icon={icon} iconClassName={iconClassName} className={`h-11 w-11 rounded-xl ${badgeClassName}`} />
      <div>
        <p className="text-xs uppercase tracking-wider text-zinc-400">{label}</p>
        <p className={`font-display text-xl font-bold ${valueClassName}`}>{value}</p>
      </div>
    </article>
  )
}

/** Page title + optional one-line subtitle, shared by all authed pages. */
export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <header className="mb-8">
      <h1 className="font-display text-2xl font-bold text-white sm:text-3xl">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-zinc-400">{subtitle}</p>}
    </header>
  )
}
