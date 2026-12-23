import { Link } from 'react-router-dom'
import { Clock, Loader2, Search, Trash2 } from 'lucide-react'
import StatusBadge from '../components/StatusBadge'
import ProtectedRoute from '../components/ProtectedRoute'
import { PageHeader } from '../components/ui'
import { useDebouncedSearch, useScanManager } from '../lib/hooks'
import { formatDateTime, formatMs, relativeDate, scoreColor } from '../lib/format'

function HistoryContent() {
  const { data, loading, deletingId, load, handleDelete } = useScanManager()
  const [search, setSearch] = useDebouncedSearch(load)

  const searchEmptyMessage = search
    ? `No scans match “${search}”.`
    : 'No scans yet — run your first scan from the dashboard.'

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <PageHeader
        title="Scan History"
        subtitle={data ? `${data.total} scan${data.total === 1 ? '' : 's'} recorded — visible only to you.` : 'Loading…'}
      />

      <div className="mb-5 flex items-center gap-2.5 rounded-xl border border-white/10 bg-surface-800/70 px-4 py-3 focus-within:border-brand-500/50">
        <Search className="h-4 w-4 shrink-0 text-zinc-400" aria-hidden />
        <input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search by hostname or URL…"
          aria-label="Search scan history"
          className="w-full bg-transparent text-sm text-white outline-none placeholder:text-zinc-500"
        />
      </div>

      {loading && !data ? (
        <div className="grid place-items-center py-20">
          <Loader2 className="h-7 w-7 animate-spin text-brand-400" aria-hidden />
        </div>
      ) : data && data.items.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-sm text-zinc-300">{searchEmptyMessage}</p>
          <Link to="/dashboard" className="mt-4 inline-block text-sm font-semibold text-brand-400 hover:text-brand-300">
            Go to dashboard →
          </Link>
        </div>
      ) : (
        data && (
          <div className="card overflow-hidden">
            <div className="hidden grid-cols-12 gap-3 border-b border-white/5 px-5 py-3 text-[11px] uppercase tracking-wider text-zinc-400 sm:grid">
              <span className="col-span-4">Website</span>
              <span className="col-span-3">Checks</span>
              <span className="col-span-2">Response</span>
              <span className="col-span-2 text-right">Score</span>
              <span className="col-span-1" />
            </div>
            <ul className="divide-y divide-white/5">
              {data.items.map((item) => (
                <li key={item.id} className="grid grid-cols-2 items-center gap-3 px-5 py-4 sm:grid-cols-12">
                  <div className="col-span-2 min-w-0 sm:col-span-4">
                    <Link to={`/scan/${item.id}`} className="block truncate font-medium text-white hover:text-brand-300">
                      {item.hostname}
                    </Link>
                    <p className="mt-0.5 flex items-center gap-1.5 text-xs text-zinc-400">
                      <Clock className="h-3 w-3" aria-hidden />
                      {relativeDate(item.created_at)} · {formatDateTime(item.created_at)}
                    </p>
                  </div>
                  <div className="col-span-2 flex flex-wrap gap-1.5 sm:col-span-3">
                    {item.https_status && <StatusBadge status={item.https_status} size="sm" />}
                    {item.headers_status && <StatusBadge status={item.headers_status} size="sm" />}
                    {item.cookies_status && <StatusBadge status={item.cookies_status} size="sm" />}
                    {item.tls_status && <StatusBadge status={item.tls_status} size="sm" />}
                  </div>
                  <div className="col-span-1 text-xs text-zinc-400 sm:col-span-2">
                    {formatMs(item.response_time_ms)}
                  </div>
                  <div className="col-span-1 text-right sm:col-span-2">
                    <span className={`font-mono text-lg font-bold ${scoreColor(item.security_score)}`}>
                      {item.security_score}
                    </span>
                    <span className="text-xs text-zinc-400">/100</span>
                  </div>
                  <div className="col-span-2 flex justify-end sm:col-span-1">
                    <button
                      onClick={() => void handleDelete(item.id)}
                      disabled={deletingId === item.id}
                      className="rounded-lg p-1.5 text-zinc-400 transition-colors hover:bg-red-500/10 hover:text-red-300"
                      aria-label={`Delete scan of ${item.hostname}`}
                    >
                      {deletingId === item.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" aria-hidden />}
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )
      )}
    </div>
  )
}

export default function HistoryPage() {
  return (
    <ProtectedRoute>
      <HistoryContent />
    </ProtectedRoute>
  )
}
