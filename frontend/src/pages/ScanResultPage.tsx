import { useEffect, useState } from 'react'
import { Link, useLocation, useParams, useSearchParams } from 'react-router-dom'
import {
  ArrowLeft,
  Clock,
  Cookie,
  Globe,
  Loader2,
  LockKeyhole,
  Server,
  ShieldAlert,
  ShieldCheck,
  Waypoints,
} from 'lucide-react'
import ScoreRing from '../components/ScoreRing'
import StatusBadge from '../components/StatusBadge'
import AssistantPanel from '../components/AssistantPanel'
import CollapsibleCard from '../components/CollapsibleCard'
import ProtectedRoute from '../components/ProtectedRoute'
import { fetchScan, runScan } from '../lib/api'
import { formatDateTime, formatMs, titleCaseHeader } from '../lib/format'
import { HEADER_DISPLAY_NAMES } from '../lib/headers'
import type { ScanReport } from '../types/api'

const RATING_STYLE: Record<string, string> = {
  Excellent: 'text-brand-300',
  Good: 'text-white',
  'Needs Improvement': 'text-zinc-300',
  'High Risk': 'text-brand-400',
}

function DetailRow({ label, value }: { label: string; value: string | number | null | undefined }) {
  return (
    <div className="flex items-start justify-between gap-4 py-1.5">
      <span className="text-sm text-zinc-400">{label}</span>
      <span className="text-right text-sm font-medium text-zinc-200">{value ?? '—'}</span>
    </div>
  )
}

type ReportPhase =
  | { kind: 'ready'; report: ScanReport }
  | { kind: 'loading'; targetUrl: string }
  | { kind: 'error'; message: string }

/**
 * Single pipeline resolving the report from whichever source is available:
 * router state → live scan by ?url= → fetch by :id → error.
 */
function useScanReport(): ReportPhase {
  const { id } = useParams()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const initialReport = (location.state as { report?: ScanReport } | null)?.report ?? null
  const targetUrl = searchParams.get('url')

  const [phase, setPhase] = useState<ReportPhase>(() => {
    if (initialReport) return { kind: 'ready', report: initialReport }
    if (targetUrl) return { kind: 'loading', targetUrl }
    if (id) return { kind: 'loading', targetUrl: '' }
    return { kind: 'error', message: 'No scan specified.' }
  })

  useEffect(() => {
    if (phase.kind !== 'loading') return
    let cancelled = false

    const request = phase.targetUrl
      ? runScan(phase.targetUrl).then(setReportReady)
      : fetchScan(id!).then(setReportReady)

    function setReportReady(report: ScanReport) {
      if (!cancelled) setPhase({ kind: 'ready', report })
    }

    request.catch((err: unknown) => {
      if (cancelled) return
      setPhase({
        kind: 'error',
        message:
          phase.targetUrl
            ? err instanceof Error
              ? err.message
              : 'Scan failed.'
            : 'This scan could not be loaded. It may have been deleted.',
      })
    })

    return () => {
      cancelled = true
    }
  }, [phase, id])

  return phase
}

function ScanResultContent() {
  const phase = useScanReport()

  if (phase.kind === 'loading') {
    return (
      <div className="grid min-h-[60vh] place-items-center text-center" role="status">
        <div>
          <div className="relative mx-auto mb-6 h-24 w-24 overflow-hidden rounded-2xl border border-brand-500/30 bg-surface-800">
            <div className="animate-scanline absolute inset-x-0 top-0 h-1 bg-brand-400 shadow-[0_0_12px_2px_rgba(52,211,153,0.7)]" />
          </div>
          <p className="flex items-center gap-2 text-sm text-zinc-400">
            <Loader2 className="h-4 w-4 animate-spin text-brand-400" aria-hidden />
            Running passive security checks…
          </p>
          <p className="mt-2 text-xs text-zinc-400">DNS validation → TLS inspection → headers → cookies → scoring</p>
        </div>
      </div>
    )
  }

  if (phase.kind === 'error') {
    return (
      <div className="mx-auto grid min-h-[50vh] max-w-lg place-items-center px-4 text-center">
        <div>
          <ShieldAlert className="mx-auto mb-4 h-10 w-10 text-brand-400" aria-hidden />
          <h1 className="text-lg font-semibold text-white">Scan failed</h1>
          <p className="mt-2 text-sm text-zinc-400">{phase.message}</p>
          <Link to="/dashboard" className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-brand-400 hover:text-brand-300">
            <ArrowLeft className="h-4 w-4" aria-hidden />
            Back to dashboard
          </Link>
        </div>
      </div>
    )
  }

  const { report } = phase
  const httpsOk = report.https.status === 'PASS'

  // Per-section color rules kept verbatim from the previous implementation.
  const summaryCells = [
    {
      label: 'HTTPS',
      status: report.https.status,
      className: httpsOk ? 'text-brand-300' : 'text-brand-400',
    },
    {
      label: 'TLS',
      status: report.ssl_tls.status,
      className: report.ssl_tls.status === 'PASS' ? 'text-brand-300' : 'text-brand-400',
    },
    {
      label: 'Headers',
      status: report.headers.status,
      className:
        report.headers.status === 'PASS'
          ? 'text-brand-300'
          : report.headers.status === 'FAIL'
            ? 'text-brand-400'
            : 'text-brand-400',
    },
    {
      label: 'Cookies',
      status: report.cookies.status,
      className:
        report.cookies.status === 'PASS'
          ? 'text-brand-300'
          : report.cookies.status === 'INFO'
            ? 'text-zinc-300'
            : 'text-brand-400',
    },
  ]

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      {/* Header */}
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to="/dashboard" className="mb-2 inline-flex items-center gap-1.5 text-xs text-zinc-400 hover:text-brand-300">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
            Dashboard
          </Link>
          <h1 className="font-display flex flex-wrap items-center gap-2 text-2xl font-bold text-white">
            <Globe className="h-6 w-6 text-brand-400" aria-hidden />
            <span className="break-all">{report.hostname}</span>
          </h1>
          <p className="mt-1 text-xs text-zinc-400">
            Scanned {formatDateTime(report.scan_time)} · completed in {formatMs(report.scan_duration_ms)}
          </p>
        </div>
        <div className="text-right">
          <div className="text-xs uppercase tracking-wider text-zinc-400">Security Score</div>
          <div className="font-mono text-3xl font-bold text-white">
            {report.security_score}
            <span className="text-base text-zinc-400"> / 100</span>
          </div>
          <div className={`text-sm font-semibold ${RATING_STYLE[report.rating] ?? 'text-zinc-300'}`}>{report.rating}</div>
        </div>
      </header>

      {/* Recommendations banner */}
      {report.recommendations.length > 0 && (
        <section className="card mb-6 border-brand-500/20 bg-brand-500/[0.04] p-5" aria-label="Prioritized recommendations">
          <h2 className="font-display mb-3 flex items-center gap-2 font-semibold text-white">
            <ShieldAlert className="h-4.5 w-4.5 text-brand-400" aria-hidden />
            Prioritized recommendations
          </h2>
          <ol className="grid gap-2.5 md:grid-cols-2">
            {report.recommendations.slice(0, 6).map((rec, index) => (
              <li key={index} className="flex gap-3 rounded-lg border border-white/5 bg-black/20 p-3">
                <span
                  className={`mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full text-[10px] font-bold ${
                    rec.priority === 'high'
                      ? 'bg-white/15 text-white'
                      : rec.priority === 'medium'
                        ? 'bg-brand-500/20 text-brand-300'
                        : 'bg-white/10 text-zinc-300'
                  }`}
                  aria-label={`${rec.priority} priority`}
                >
                  {index + 1}
                </span>
                <div>
                  <p className="text-sm font-medium text-zinc-100">{rec.title}</p>
                  <p className="mt-0.5 text-xs leading-relaxed text-zinc-400">{rec.description}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left column: checks */}
        <div className="space-y-4 lg:col-span-2">
          {/* HTTPS */}
          <CollapsibleCard
            title="HTTPS & Redirect Policy"
            icon={LockKeyhole}
            iconClassName="h-4.5 w-4.5 text-brand-400"
            status={<StatusBadge status={report.https.status} />}
            defaultOpen
          >
            <p className="mb-3 text-sm text-zinc-400">{report.https.detail}</p>
            <DetailRow label="Uses HTTPS" value={report.https.uses_https ? 'Yes' : 'No'} />
            <DetailRow label="HTTP → HTTPS redirect" value={report.https.http_to_https_redirect ? 'Yes (PASS)' : 'Not detected (WARNING)'} />
          </CollapsibleCard>

          {/* TLS */}
          <CollapsibleCard
            title="SSL / TLS Certificate"
            icon={ShieldCheck}
            status={<StatusBadge status={report.ssl_tls.status} />}
            defaultOpen
          >
            <DetailRow label="Issuer" value={report.ssl_tls.issuer} />
            <DetailRow label="Subject" value={report.ssl_tls.subject} />
            <DetailRow label="Valid from" value={report.ssl_tls.valid_from} />
            <DetailRow label="Valid until" value={report.ssl_tls.valid_until} />
            <DetailRow
              label="Days until expiry"
              value={report.ssl_tls.days_until_expiry != null ? `${report.ssl_tls.days_until_expiry} days` : null}
            />
            <DetailRow label="Negotiated version" value={report.ssl_tls.tls_version} />
            {report.ssl_tls.error && <p className="mt-2 text-sm text-red-300">{report.ssl_tls.error}</p>}
          </CollapsibleCard>

          {/* Headers */}
          <CollapsibleCard
            title="Security Headers"
            icon={ShieldCheck}
            status={<StatusBadge status={report.headers.status} />}
            defaultOpen
          >
            <p className="mb-4 text-xs text-zinc-400">
              {report.headers.present_count} of {report.headers.total_count} tracked headers present
            </p>
            <ul className="space-y-3">
              {report.headers.checks.map((check) => (
                <li key={check.header} className="rounded-xl border border-white/5 bg-black/20 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-mono text-sm font-semibold text-zinc-100">
                      {HEADER_DISPLAY_NAMES[check.header] ?? titleCaseHeader(check.header)}
                    </p>
                    <StatusBadge status={check.status} size="sm" />
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-zinc-400">{check.detail}</p>
                  {check.recommendation && (
                    <p className="mt-1.5 text-xs leading-relaxed text-brand-200">
                      Recommendation: {check.recommendation}
                    </p>
                  )}
                  {check.value && (
                    <p className="mt-2 truncate rounded bg-black/40 px-2 py-1 font-mono text-[11px] text-zinc-400" title={check.value}>
                      {check.value}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          </CollapsibleCard>

          {/* Cookies */}
          <CollapsibleCard
            title="Cookie Security"
            icon={Cookie}
            status={<StatusBadge status={report.cookies.status} />}
            defaultOpen
          >
            {report.cookies.cookies.length === 0 ? (
              <p className="text-sm text-zinc-400">{report.cookies.detail}</p>
            ) : (
              <div className="space-y-3">
                {report.cookies.cookies.map((cookie) => (
                  <div key={cookie.cookie_name} className="rounded-xl border border-white/5 bg-black/20 p-3.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-mono text-sm font-semibold text-zinc-100">{cookie.cookie_name}</p>
                      <StatusBadge status={report.cookies.status} size="sm" />
                    </div>
                    <div className="mt-3 grid grid-cols-3 gap-2">
                      {(
                        [
                          ['Secure', cookie.secure],
                          ['HttpOnly', cookie.http_only],
                          ['SameSite', cookie.same_site],
                        ] as const
                      ).map(([label, status]) => (
                        <div key={label} className="rounded-lg bg-white/[0.03] p-2 text-center">
                          <p className="text-[10px] uppercase tracking-wider text-zinc-400">{label}</p>
                          <div className="mt-1 flex justify-center">
                            <StatusBadge status={status} size="sm" />
                          </div>
                        </div>
                      ))}
                    </div>
                    <p className="mt-2.5 text-xs leading-relaxed text-zinc-400">{cookie.detail}</p>
                    {cookie.recommendation && (
                      <p className="mt-1 text-xs leading-relaxed text-brand-200">Recommendation: {cookie.recommendation}</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CollapsibleCard>

          {/* Redirects */}
          <CollapsibleCard
            title="Redirect Chain"
            icon={Waypoints}
            status={<StatusBadge status={report.redirects.status} />}
            defaultOpen={false}
          >
            <p className="mb-3 text-sm text-zinc-400">{report.redirects.detail}</p>
            {report.redirects.hops.length > 0 && (
              <ol className="space-y-2">
                {report.redirects.hops.map((hop, index) => (
                  <li key={index} className="flex items-center gap-3 rounded-lg bg-black/20 px-3 py-2 font-mono text-xs">
                    <span className="grid h-5 w-5 place-items-center rounded bg-white/5 text-[10px] text-zinc-400">{index + 1}</span>
                    <span className={hop.status_code && hop.status_code >= 300 && hop.status_code < 400 ? 'text-zinc-200' : 'text-zinc-400'}>
                      {hop.status_code ?? '—'}
                    </span>
                    <span className="truncate text-zinc-400">{hop.url}</span>
                  </li>
                ))}
              </ol>
            )}
          </CollapsibleCard>

          {/* HTTP analysis */}
          <CollapsibleCard title="HTTP Analysis" icon={Server} status={<StatusBadge status="INFO" />} defaultOpen={false}>
            <DetailRow label="Final status code" value={report.http_analysis.final_status_code} />
            <DetailRow label="Response time" value={formatMs(report.http_analysis.response_time_ms)} />
            <DetailRow label="Server header" value={report.http_analysis.server} />
            <DetailRow label="Content type" value={report.http_analysis.content_type} />
            <DetailRow
              label="Content length"
              value={report.http_analysis.content_length_bytes != null ? `${report.http_analysis.content_length_bytes} bytes` : null}
            />
          </CollapsibleCard>
        </div>

        {/* Right column */}
        <div className="space-y-4">
          <section className="card flex flex-col items-center p-6">
            <ScoreRing score={report.security_score} size={180} label={report.rating} />
            <div className="mt-4 grid w-full grid-cols-2 gap-2 text-center text-xs">
              {summaryCells.map(({ label, status, className }) => (
                <div key={label} className="rounded-lg bg-white/[0.03] p-2.5">
                  <p className="text-zinc-400">{label}</p>
                  <p className={`mt-1 font-semibold ${className}`}>{status}</p>
                </div>
              ))}
            </div>
          </section>

          <section className="card p-5">
            <h2 className="font-display mb-3 flex items-center gap-2 text-sm font-semibold text-white">
              <Clock className="h-4 w-4 text-brand-400" aria-hidden />
              Response time
            </h2>
            <p className="font-mono text-3xl font-bold text-white">{formatMs(report.http_analysis.response_time_ms)}</p>
            <p className="mt-1 text-xs text-zinc-400">Measured on the final HTTPS response.</p>
          </section>

          <AssistantPanel scanId={report.id} />
        </div>
      </div>
    </div>
  )
}

export default function ScanResultPage() {
  return (
    <ProtectedRoute>
      <ScanResultContent />
    </ProtectedRoute>
  )
}
