import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Cookie,
  Fingerprint,
  Gauge,
  LockKeyhole,
  ScanSearch,
  ShieldCheck,
  Sparkles,
  Waypoints,
} from 'lucide-react'
import ScanInput from '../components/ScanInput'
import { useAuth } from '../context/AuthContext'
import { scanUrlParam } from '../lib/format'

const FEATURES = [
  {
    icon: LockKeyhole,
    title: 'HTTPS & TLS Analysis',
    description: 'Certificate validity, issuer, expiry countdown and HTTP→HTTPS redirect verification.',
  },
  {
    icon: ShieldCheck,
    title: 'Security Headers',
    description: 'Grades CSP, HSTS, X-Frame-Options, nosniff, Referrer-Policy and Permissions-Policy.',
  },
  {
    icon: Cookie,
    title: 'Cookie Audit',
    description: 'Checks Secure, HttpOnly and SameSite attributes on every cookie the site sets.',
  },
  {
    icon: Waypoints,
    title: 'Redirect & HTTP Insight',
    description: 'Maps redirect chains, response codes, timing and server headers.',
  },
  {
    icon: Gauge,
    title: 'Transparent Score',
    description: 'A 0–100 score from published weights — every point is explainable, no black box.',
  },
  {
    icon: Sparkles,
    title: 'AI Security Assistant',
    description: 'Ask what any header does and get plain-language, prioritized guidance.',
  },
]

const STEPS = [
  { title: 'Enter your URL', text: 'Type the address of a site you own or are authorized to test.' },
  { title: 'Passive checks run', text: 'A few polite, unauthenticated requests — like a browser visit, never an attack.' },
  { title: 'Get your report', text: 'Score, per-check statuses, prioritized fixes and a shareable history.' },
]

export default function LandingPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [scanning, setScanning] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleScan = (url: string) => {
    setScanning(true)
    setError(null)
    if (user) {
      navigate(scanUrlParam(url))
    } else {
      navigate('/login', { state: { from: scanUrlParam(url) } })
    }
  }

  return (
    <div>
      {/* Hero */}
      <section className="hero-grid relative overflow-hidden">
        <div className="mx-auto max-w-4xl px-4 pb-20 pt-16 text-center sm:px-6 sm:pt-24">
          <p className="animate-fade-up mx-auto mb-5 inline-flex items-center gap-2 rounded-full border border-brand-500/30 bg-brand-500/10 px-4 py-1.5 text-xs font-medium text-brand-300">
            <Fingerprint className="h-3.5 w-3.5" aria-hidden />
            Defensive security scanning — safe &amp; non-intrusive
          </p>
          <h1 className="font-display animate-fade-up text-balance text-4xl font-bold leading-tight tracking-tight text-white sm:text-6xl">
            Check your website's <span className="text-gradient">security configuration</span> in seconds
          </h1>
          <p className="animate-fade-up mx-auto mt-5 max-w-2xl text-pretty text-base text-zinc-200 sm:text-lg">
            SecureScan runs passive, non-intrusive checks on HTTPS, TLS certificates, security headers,
            cookies and redirects — then explains exactly what to fix and why.
          </p>

          <div className="animate-fade-up mx-auto mt-9 max-w-2xl">
            <ScanInput onScan={handleScan} scanning={scanning} error={error} />
          </div>

          <ul className="mt-7 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-zinc-400">
            <li className="flex items-center gap-1.5">
              <ShieldCheck className="h-3.5 w-3.5 text-brand-400" aria-hidden /> Read-only checks
            </li>
            <li className="flex items-center gap-1.5">
              <ScanSearch className="h-3.5 w-3.5 text-brand-400" aria-hidden /> No exploitation, ever
            </li>
            <li className="flex items-center gap-1.5">
              <LockKeyhole className="h-3.5 w-3.5 text-brand-400" aria-hidden /> Your history stays private
            </li>
          </ul>
        </div>
      </section>

      {/* Features */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6" aria-labelledby="features-heading">
        <h2 id="features-heading" className="font-display text-center text-2xl font-bold text-white sm:text-3xl">
          Everything an external audit should start with
        </h2>
        <p className="mx-auto mt-3 max-w-2xl text-center text-sm text-zinc-200">
          The foundation checks that catch the most common configuration mistakes — the ones attackers look for first.
        </p>
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, description }) => (
            <article key={title} className="card group p-6 transition-colors hover:border-brand-500/30">
              <span className="mb-4 grid h-10 w-10 place-items-center rounded-lg bg-brand-500/10 ring-1 ring-brand-500/30 transition-colors group-hover:bg-brand-500/20">
                <Icon className="h-5 w-5 text-brand-400" aria-hidden />
              </span>
              <h3 className="font-display font-semibold text-white">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-zinc-300">{description}</p>
            </article>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="border-y border-white/5 bg-surface-900/50 py-16" aria-labelledby="how-heading">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <h2 id="how-heading" className="font-display text-center text-2xl font-bold text-white sm:text-3xl">
            Three steps to a clearer security picture
          </h2>
          <ol className="mt-10 grid gap-6 md:grid-cols-3">
            {STEPS.map((step, index) => (
              <li key={step.title} className="card relative p-6">
                <span className="absolute -top-3.5 left-6 rounded-full bg-brand-500 px-3 py-1 text-xs font-bold text-surface-950">
                  {index + 1}
                </span>
                <h3 className="font-display mt-2 font-semibold text-white">{step.title}</h3>
                <p className="mt-2 text-sm text-zinc-300">{step.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Score bands */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6" aria-labelledby="score-heading">
        <div className="grid items-center gap-10 lg:grid-cols-2">
          <div>
            <h2 id="score-heading" className="font-display text-2xl font-bold text-white sm:text-3xl">
              A score you can actually trust
            </h2>
            <p className="mt-4 text-sm leading-relaxed text-zinc-300">
              No hidden heuristics. HTTPS and TLS carry the most weight, each header has a published value,
              and cookie hygiene counts too. A PASS earns full marks, a WARNING partial credit, and a
              MISSING or FAIL earns nothing — simple, predictable, honest.
            </p>
            <div className="mt-6 flex flex-wrap gap-2 text-xs">
              <span className="rounded-full bg-brand-500/10 px-3 py-1.5 font-semibold text-brand-300 ring-1 ring-brand-500/40">90–100 Excellent</span>
              <span className="rounded-full bg-brand-500/[0.07] px-3 py-1.5 font-semibold text-brand-400 ring-1 ring-brand-500/25">75–89 Good</span>
              <span className="rounded-full bg-white/10 px-3 py-1.5 font-semibold text-zinc-200 ring-1 ring-white/25">50–74 Needs Improvement</span>
              <span className="rounded-full bg-white/5 px-3 py-1.5 font-semibold text-zinc-300 ring-1 ring-white/15">0–49 High Risk</span>
            </div>
          </div>
          <div className="card space-y-3 p-6 font-mono text-xs leading-relaxed text-zinc-300">
            <p className="text-zinc-400"># published weight model</p>
            <p>HTTPS + redirect .......... 20 pts</p>
            <p>TLS certificate .......... 15 pts</p>
            <p>Content-Security-Policy ... 12 pts</p>
            <p>Strict-Transport-Security .. 10 pts</p>
            <p>X-Frame-Options ............ 7 pts</p>
            <p>X-Content-Type-Options ..... 7 pts</p>
            <p>Referrer-Policy ............ 7 pts</p>
            <p>Permissions-Policy ......... 7 pts</p>
            <p>Cookies ................... 15 pts</p>
            <p className="text-brand-300">─────────────────────────────────</p>
            <p className="text-white">Total ..................... 100 pts</p>
          </div>
        </div>
      </section>

      {/* Disclaimer + CTA */}
      <section className="mx-auto max-w-7xl px-4 pb-20 sm:px-6">
        <div className="card flex flex-col items-center gap-5 border-brand-500/20 bg-brand-500/[0.04] p-6 text-center sm:p-8">
          <p className="max-w-3xl text-sm leading-relaxed text-zinc-100">
            <strong className="font-semibold">Scan responsibly.</strong> Only scan websites you own or have
            permission to test. SecureScan performs a handful of read-only requests — the same ones your
            browser makes on every visit — and never attempts exploitation, brute forcing or intrusion.
          </p>
          {!user && (
            <Link
              to="/signup"
              className="font-display inline-flex items-center gap-2 rounded-xl bg-brand-500 px-6 py-3 text-sm font-semibold text-black transition-colors hover:bg-brand-400"
            >
              Create a free account
              <ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
          )}
        </div>
      </section>
    </div>
  )
}
