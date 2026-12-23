import { useState } from 'react'
import type { ReactNode } from 'react'
import { ChevronDown } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

interface CollapsibleCardProps {
  title: string
  summary?: string
  icon?: LucideIcon
  iconClassName?: string
  /** Status chip rendered at the right edge (scan report sections). */
  status?: ReactNode
  defaultOpen?: boolean
  children: ReactNode
}

/**
 * Accordion card with the exact visuals of the former SectionCard
 * (ScanResultPage) and TopicCard (EducationPage).
 */
export default function CollapsibleCard({
  title,
  summary,
  icon: Icon,
  iconClassName = 'h-4.5 w-4.5 text-brand-400',
  status,
  defaultOpen = false,
  children,
}: CollapsibleCardProps) {
  const [open, setOpen] = useState(defaultOpen)

  return (
    <article className="card overflow-hidden">
      <button
        onClick={() => setOpen((o) => !o)}
        className={`flex w-full items-center ${Icon ? 'gap-3' : 'justify-between gap-4'} px-5 py-4 text-left`}
        aria-expanded={open}
      >
        {Icon ? (
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-white/5 ring-1 ring-white/10">
            <Icon className={iconClassName} aria-hidden />
          </span>
        ) : null}
        <div className="min-w-0 flex-1">
          <h2 className="font-display font-semibold text-white">{title}</h2>
          {summary && <p className="mt-1 text-sm text-zinc-400">{summary}</p>}
        </div>
        {status}
        <ChevronDown
          className={`h-4 w-4 shrink-0 text-zinc-400 transition-transform ${open ? 'rotate-180' : ''}`}
          aria-hidden
        />
      </button>
      {open && <div className="border-t border-white/5 px-5 py-4">{children}</div>}
    </article>
  )
}
