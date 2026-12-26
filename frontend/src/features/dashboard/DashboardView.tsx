import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'motion/react'
import {
  Activity,
  ArrowRight,
  Clock,
  Crosshair,
  Globe,
  LogIn,
  LogOut,
  Plus,
  Radar,
  ShieldAlert,
  Trash2,
  UserPlus,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import ScanInput from '../../components/ScanInput'
import { Badge } from '../../components/ui/badge'
import { Button } from '../../components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card'
import { EmptyState, ErrorState } from '../../components/ui/alert'
import { Skeleton } from '../../components/ui/skeleton'
import { useAuth } from '../../context/AuthContext'
import { useDashboardStats } from '../../hooks/useDashboardStats'
import { runAndSaveScan } from '../../services/scans'
import { relativeDate, scoreColor } from '../../lib/format'
import type { AuditLogEntry, ScanReport } from '../../types/api'

const ACTIVITY_META: Record<string, { label: string; icon: LucideIcon }> = {
  'auth.login': { label: 'Signed in', icon: LogIn },
  'auth.logout': { label: 'Signed out', icon: LogOut },
  'auth.registered': { label: 'Account created', icon: UserPlus },
  'target.created': { label: 'Target registered', icon: Plus },
  'target.deleted': { label: 'Target deleted', icon: Trash2 },
}

function describeActivity(entry: AuditLogEntry): { label: string; icon: LucideIcon; detail: string | null } {
  const meta = ACTIVITY_META[entry.action] ?? { label: entry.action, icon: Activity }
  if (entry.action.startsWith('auth.')) return { ...meta, detail: null }
  const hostname =
    entry.details && typeof entry.details.hostname === 'string' ? entry.details.hostname : null
  const detail =
    hostname ??
    (entry.resource_type
      ? `${entry.resource_type}${entry.resource_id ? ` #${entry.resource_id}` : ''}`
      : null)
  return { ...meta, detail }
}

const container = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { staggerChildren: 0.06 } },
}
const item = {
  hidden: { opacity: 0, y: 10 },
  show: { opacity: 1, y: 0 },
}

export default function DashboardView() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const { data: stats, loading, error, reload } = useDashboardStats()
  const [scanning, setScanning] = useState(false)
  const [scanError, setScanError] = useState<string | null>(null)

  const displayName = (user?.full_name || user?.email || 'there').split('@')[0]

  const handleQuickScan = async (url: string) => {
    setScanning(true)
    setScanError(null)
    try {
      const report: ScanReport = await runAndSaveScan(url)
      navigate(report.id != null ? `/scan/${report.id}` : '/scan', { state: { report } })
    } catch (err) {
      setScanError(err instanceof Error ? err.message : 'Scan failed. Please try again.')
    } finally {
      setScanning(false)
    }
  }

  const metrics = [
    {
      label: 'Total targets',
      value: stats?.target_count,
      icon: Crosshair,
      caption: 'Registered in your workspace',
      to: '/targets',
    },
    {
      label: 'Total scans',
      value: stats?.scan_count,
      icon: Radar,
      caption: 'Stored scan reports',
      to: '/history',
    },
    {
      label: 'Total findings',
      value: stats?.finding_count,
      icon: ShieldAlert,
      caption: 'From stored scan reports',
      to: '/history',
    },
  ]

  if (loading && !stats) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="mt-2 h-4 w-80" />
        <div className="mt-8 grid gap-4 sm:grid-cols-3">
          {[0, 1, 2].map((key) => (
            <Skeleton key={key} className="h-28 rounded-2xl" />
          ))}
        </div>
        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          <Skeleton className="h-80 rounded-2xl lg:col-span-2" />
          <Skeleton className="h-80 rounded-2xl" />
        </div>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      {/* Welcome section */}
      <motion.header
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
        className="mb-8 flex flex-wrap items-end justify-between gap-4"
      >
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-brand-400">
            Security operations
          </p>
          <h1 className="font-display mt-2 text-2xl font-bold text-white sm:text-3xl">
            Welcome back, {displayName}
          </h1>
          <p className="mt-1 text-sm text-[#A1A1AA]">
            Register authorized targets and review your assessment activity.
          </p>
        </div>
        <Button asChild>
          <Link to="/targets/new">
            <Plus className="h-4 w-4" aria-hidden />
            Add target
          </Link>
        </Button>
      </motion.header>

      {error && (
        <ErrorState
          className="mb-6"
          title="Dashboard data could not be loaded"
          message={error}
          onRetry={reload}
        />
      )}

      {/* Metrics */}
      <motion.section
        variants={container}
        initial="hidden"
        animate="show"
        className="mb-6 grid gap-4 sm:grid-cols-3"
        aria-label="Workspace metrics"
      >
        {metrics.map(({ label, value, icon: Icon, caption, to }) => (
          <motion.div key={label} variants={item}>
            <Card className="h-full">
              <CardContent className="flex items-start justify-between gap-4 p-5">
                <div>
                  <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">{label}</p>
                  <p className="font-display mt-2 text-3xl font-bold text-white">
                    {value != null ? value : loading ? '—' : '0'}
                  </p>
                  <p className="mt-1 text-[11px] text-zinc-500">{caption}</p>
                </div>
                <Link
                  to={to}
                  className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-500/10 text-brand-400 ring-1 ring-brand-500/30 transition-colors hover:bg-brand-500/20"
                  aria-label={`Open ${label}`}
                >
                  <Icon className="h-5 w-5" aria-hidden />
                </Link>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </motion.section>

      {/* Quick Scan entry point */}
      <motion.section
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1, duration: 0.25 }}
        className="mb-6"
        aria-label="Quick scan"
      >
        <Card className="border-brand-500/15 bg-gradient-to-br from-brand-500/[0.05] via-transparent to-transparent p-5 sm:p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-display flex items-center gap-2 text-base font-semibold text-white">
                <Radar className="h-4 w-4 text-brand-400" aria-hidden />
                Quick Scan
              </h2>
              <p className="mt-0.5 text-xs text-[#A1A1AA]">
                Run the preserved passive checker on an authorized site. Results are saved to your history.
              </p>
            </div>
            <Badge variant="secondary">
              <Clock className="h-3 w-3" aria-hidden />
              {stats?.last_scan_at ? `Last scan ${relativeDate(stats.last_scan_at)}` : 'No scans yet'}
            </Badge>
          </div>
          <ScanInput onScan={handleQuickScan} scanning={scanning} error={scanError} />
        </Card>
      </motion.section>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Recent scans */}
        <Card className="lg:col-span-2">
          <CardHeader className="flex-row items-center justify-between space-y-0 border-b border-white/[0.08]">
            <div>
              <CardTitle>Recent scans</CardTitle>
              <CardDescription>Your latest stored scan reports.</CardDescription>
            </div>
            <Link
              to="/history"
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-400 hover:text-brand-300"
            >
              View all
              <ArrowRight className="h-3.5 w-3.5" aria-hidden />
            </Link>
          </CardHeader>
          <CardContent className="p-0">
            {stats && stats.recent_scans.length === 0 ? (
              <EmptyState
                icon={<Radar className="h-5 w-5" aria-hidden />}
                title="No scans yet"
                description="Use Quick Scan above or start a scan from the Scan page to see real results here."
              />
            ) : (
              <ul className="divide-y divide-white/[0.06]">
                {(stats?.recent_scans ?? []).map((scan) => (
                  <li key={scan.id}>
                    <Link
                      to={`/scan/${scan.id}`}
                      className="flex items-center gap-3 px-5 py-3.5 transition-colors hover:bg-white/[0.03]"
                    >
                      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-white/[0.04] text-zinc-400 ring-1 ring-white/[0.08]">
                        <Globe className="h-4 w-4" aria-hidden />
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium text-white">{scan.hostname}</p>
                        <p className="mt-0.5 flex items-center gap-1.5 text-xs text-zinc-500">
                          <Clock className="h-3 w-3" aria-hidden />
                          {relativeDate(scan.created_at)}
                        </p>
                      </div>
                      <span className={`font-mono text-sm font-bold ${scoreColor(scan.security_score)}`}>
                        {scan.security_score}
                        <span className="text-xs font-normal text-zinc-500">/100</span>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        {/* Recent activity */}
        <Card>
          <CardHeader className="border-b border-white/[0.08]">
            <CardTitle>Recent activity</CardTitle>
            <CardDescription>Audit events from your account.</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            {stats && stats.recent_activity.length === 0 ? (
              <EmptyState
                icon={<Activity className="h-5 w-5" aria-hidden />}
                title="No activity yet"
                description="Sign-ins, target changes and other account events will appear here."
              />
            ) : (
              <ul className="divide-y divide-white/[0.06]">
                {(stats?.recent_activity ?? []).map((entry) => {
                  const { label, icon: Icon, detail } = describeActivity(entry)
                  return (
                    <li key={entry.id} className="flex items-start gap-3 px-5 py-3">
                      <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-brand-500/10 text-brand-400 ring-1 ring-brand-500/25">
                        <Icon className="h-3.5 w-3.5" aria-hidden />
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm text-zinc-200">{label}</p>
                        <p className="truncate text-xs text-zinc-500">
                          {detail ? `${detail} · ` : ''}
                          {relativeDate(entry.created_at)}
                        </p>
                      </div>
                    </li>
                  )
                })}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
