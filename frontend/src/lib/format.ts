export function scoreColor(score: number): string {
  if (score >= 90) return 'text-brand-300'
  if (score >= 75) return 'text-brand-300'
  if (score >= 50) return 'text-brand-400'
  return 'text-brand-400'
}

export function scoreRingColor(score: number): string {
  if (score >= 90) return '#ff9a85'
  if (score >= 75) return '#ff6147'
  if (score >= 50) return '#ff3b1f'
  return '#991b1b'
}

/**
 * Parse an API timestamp. The backend stores naive UTC datetimes (serialized
 * without a timezone suffix), so treat any timestamp without a zone as UTC
 * instead of letting the browser read it as local time.
 */
function parseApiDate(iso: string): Date {
  if (!iso) return new Date(Number.NaN)
  const hasZone = /(?:[zZ]|[+-]\d{2}:?\d{2})$/.test(iso)
  return new Date(hasZone ? iso : `${iso}Z`)
}

export function formatDateTime(iso: string): string {
  const date = parseApiDate(iso)
  if (Number.isNaN(date.getTime())) return iso
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function relativeDate(iso: string): string {
  const date = parseApiDate(iso)
  if (Number.isNaN(date.getTime())) return iso
  const diffMs = Date.now() - date.getTime()
  const minutes = Math.floor(diffMs / 60_000)
  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days === 1) return 'Yesterday'
  if (days < 7) return `${days}d ago`
  return formatDateTime(iso)
}

export function formatMs(ms: number | null | undefined): string {
  if (ms == null) return '—'
  if (ms < 1000) return `${ms} ms`
  return `${(ms / 1000).toFixed(2)} s`
}

export function titleCaseHeader(field: string): string {
  return field
    .split('-')
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join('-')
}

/** Builds the /scan?url=… navigation target for a new scan. */
export function scanUrlParam(url: string): string {
  return `/scan?url=${encodeURIComponent(url)}`
}

/** "—" when a stat is unknown, otherwise "value/100" with its score color. */
export function statsValue(score: number | null | undefined): { text: string; className: string } {
  if (score == null) return { text: '—', className: 'text-white' }
  return { text: `${score}/100`, className: scoreColor(score) }
}
