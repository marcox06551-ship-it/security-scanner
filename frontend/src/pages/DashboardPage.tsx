import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Clock, Gauge, History, Loader2, Radar, Trash2 } from 'lucide-react'
import ScanInput from '../components/ScanInput'
import StatusBadge from '../components/StatusBadge'
import AssistantPanel from '../components/AssistantPanel'
import { PageHeader, StatCard } from '../components/ui'
import ProtectedRoute from '../components/ProtectedRoute'
import { fetchStats, runAndSaveScan } from '../lib/api'
import { useScanManager } from '../lib/hooks'
import { formatMs, relativeDate, scoreColor, statsValue } from '../lib/format'
import type { ScanReport, ScanStats } from '../types/api'

function DashboardContent() {
  const navigate = useNavigate()
  const [scanning, setScanning] = useState(false)
  const [scanError, setScanError] = useState<string | null>(null)
  const [stats, setStats] = useState<ScanStats | null>(null)
  const { data: history, deletingId, handleDelete } = useScanManager({ limit: 6, loadingFlag: false })

  const loadStats = useCallback(() => {
    fetchStats().then(setStats).catch(() => setStats(null))
  }, [])

  useEffect(() => {
    loadStats()
  }, [loadStats])

  const handleScan = async (url: string) => {
    setScanning(true)
    setScanError(null)
    try {
      const report: ScanReport = await runAndSaveScan(url)
      navigate(`/scan/${report.id}`, { state: { report } })
    } catch (err) {
      setScanError(err instanceof Error ? err.message : 'Scan failed. Please try again.')
    } finally {
      setScanning(false)
    }
  }

  const average = statsValue(stats?.average_score)
  const best = statsValue(stats?.best_score)

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <PageHeader title="Security Dashboard" subtitle="Run a new scan or review your recent results." />

      <section className="card animate-fade-up mb-8 p-5 sm:p-6" aria-label="New scan">
        <ScanInput onScan={handleScan} scanning={scanning} error={scanError} autoFocus />
        {scanning && (
          <div className="relative mt-4 h-1.5 overflow-hidden rounded-full bg-white/5" role="status" aria-label="Scanning in progress">
            <div className="animate-scanline absolute inset-x-0 top-0 h-full bg-gradient-to-r from-brand-500 via-accent-400 to-brand-500" />
          </div>
        )}
      </section>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Stats cards */}
        <div className="grid gap-4 sm:grid-cols-3 lg:col-span-3 lg:grid-cols-3">
          <StatCard icon={Radar} label="Total scans" value={stats?.total_scans != null ? String(stats.total_scans) : '—'} />
          <StatCard
            icon={Gauge}
            badgeClassName="bg-accent-500/10 ring-1 ring-accent-500/30"
            iconClassName="h-5 w-5 text-accent-400"
            label="Average score"
            value={average.text}
            valueClassName={average.className}
          />
          <StatCard
            icon={History}
            badgeClassName="bg-white/10 ring-1 ring-white/20"
            iconClassName="h-5 w-5 text-white"
            label="Best score"
            value={best.text}
            valueClassName={best.className}
          />
        </div>

        {/* Recent scans */}
        <section className="card lg:col-span-2" aria-label="Recent scans">
          <div className="flex items-center justify-between border-b border-white/5 px-5 py-4">
            <h2 className="font-semibold text-white">Recent scans</h2>
            <Link to="/history" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-400 hover:text-brand-300">
              View all
              <ArrowRight className="h-3.5 w-3.5" aria-hidden />
            </Link>
          </div>

          {history == null ? (
            <div className="grid place-items-center p-10">
              <Loader2 className="h-6 w-6 animate-spin text-brand-400" aria-hidden />
            </div>
          ) : history.items.length === 0 ? (
            <div className="p-10 text-center text-sm text-zinc-400">
              No scans yet. Run your first scan above to see results here.
            </div>
          ) : (
            <ul className="divide-y divide-white/5">
              {history.items.map((item) => (
                <li key={item.id} className="flex items-center gap-3 px-5 py-3.5">
                  <Link to={`/scan/${item.id}`} className="min-w-0 flex-1">
                    <p className="truncate font-medium text-white hover:text-brand-300">{item.hostname}</p>
                    <p className="mt-0.5 flex items-center gap-2 text-xs text-zinc-400">
                      <Clock className="h-3 w-3" aria-hidden />
                      {relativeDate(item.created_at)}
                      {item.response_time_ms != null && <> · {formatMs(item.response_time_ms)}</>}
                    </p>
                  </Link>
                  <div className="hidden items-center gap-1.5 sm:flex">
                    {item.https_status && <StatusBadge status={item.https_status} size="sm" />}
                    {item.headers_status && <StatusBadge status={item.headers_status} size="sm" />}
                  </div>
                  <span className={`w-12 text-right font-mono text-sm font-bold ${scoreColor(item.security_score)}`}>
                    {item.security_score}
                  </span>
                  <button
                    onClick={() => void handleDelete(item.id)}
                    disabled={deletingId === item.id}
                    className="rounded-lg p-1.5 text-zinc-400 transition-colors hover:bg-red-500/10 hover:text-red-300"
                    aria-label={`Delete scan of ${item.hostname}`}
                  >
                    {deletingId === item.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" aria-hidden />}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* Assistant */}
        <div className="lg:col-span-1">
          <AssistantPanel />
        </div>
      </div>
    </div>
  )
}

export default function DashboardPage() {
  return (
    <ProtectedRoute>
      <DashboardContent />
    </ProtectedRoute>
  )
}
