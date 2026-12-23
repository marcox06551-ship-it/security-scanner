import { AlertTriangle, CheckCircle2, Info, MinusCircle, ShieldAlert, ShieldQuestion } from 'lucide-react'
import type { Status } from '../types/api'

const CONFIG: Record<string, { label: string; icon: typeof CheckCircle2; classes: string }> = {
  PASS: { label: 'PASS', icon: CheckCircle2, classes: 'bg-emerald-500/10 text-emerald-300 ring-emerald-500/40' },
  WARNING: { label: 'WARNING', icon: AlertTriangle, classes: 'bg-amber-500/10 text-amber-300 ring-amber-500/40' },
  FAIL: { label: 'FAIL', icon: ShieldAlert, classes: 'bg-red-500/10 text-red-300 ring-red-500/40' },
  MISSING: { label: 'MISSING', icon: MinusCircle, classes: 'bg-zinc-500/10 text-zinc-300 ring-zinc-500/40' },
  ERROR: { label: 'ERROR', icon: ShieldQuestion, classes: 'bg-orange-500/10 text-orange-300 ring-orange-500/40' },
  INFO: { label: 'INFO', icon: Info, classes: 'bg-zinc-500/10 text-zinc-300 ring-zinc-500/40' },
}

export default function StatusBadge({ status, size = 'md' }: { status: Status | string; size?: 'sm' | 'md' }) {
  const config = CONFIG[status] ?? CONFIG.INFO
  const Icon = config.icon
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-semibold uppercase tracking-wide ring-1 ${config.classes} ${
        size === 'sm' ? 'px-2 py-0.5 text-[10px]' : 'px-2.5 py-1 text-xs'
      }`}
    >
      <Icon className={size === 'sm' ? 'h-3 w-3' : 'h-3.5 w-3.5'} aria-hidden />
      {config.label}
    </span>
  )
}
