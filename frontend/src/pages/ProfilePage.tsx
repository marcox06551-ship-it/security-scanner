import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, Award, CalendarDays, Mail, Radar, ShieldCheck } from 'lucide-react'
import ProtectedRoute from '../components/ProtectedRoute'
import { PageHeader, StatCard } from '../components/ui'
import { fetchStats } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { statsValue } from '../lib/format'
import type { ScanStats } from '../types/api'

function ProfileContent() {
  const { user } = useAuth()
  const [stats, setStats] = useState<ScanStats | null>(null)

  useEffect(() => {
    fetchStats().then(setStats).catch(() => setStats(null))
  }, [])

  const memberSince = user ? new Date(user.created_at) : null
  const average = statsValue(stats?.average_score)
  const best = statsValue(stats?.best_score)

  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6">
      <PageHeader title="Profile & Settings" subtitle="Your account and scanning overview." />

      <section className="card mb-6 p-6" aria-label="Account information">
        <div className="flex items-center gap-4">
          <span className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-500/15 text-xl font-bold text-brand-300 ring-1 ring-brand-500/40">
            {(user?.email ?? '?').charAt(0).toUpperCase()}
          </span>
          <div className="min-w-0">
            <p className="truncate text-lg font-semibold text-white">{user?.full_name || 'SecureScan user'}</p>
            <p className="flex items-center gap-1.5 text-sm text-zinc-400">
              <Mail className="h-3.5 w-3.5" aria-hidden />
              <span className="truncate">{user?.email}</span>
            </p>
          </div>
        </div>
        <dl className="mt-6 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl bg-white/[0.03] p-4">
            <dt className="flex items-center gap-1.5 text-xs uppercase tracking-wider text-zinc-400">
              <CalendarDays className="h-3.5 w-3.5" aria-hidden />
              Member since
            </dt>
            <dd className="mt-1 text-sm font-medium text-zinc-100">
              {memberSince && !Number.isNaN(memberSince.getTime()) ? memberSince.toLocaleDateString() : '—'}
            </dd>
          </div>
          <div className="rounded-xl bg-white/[0.03] p-4">
            <dt className="flex items-center gap-1.5 text-xs uppercase tracking-wider text-zinc-400">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden />
              Account security
            </dt>
            <dd className="mt-1 text-sm font-medium text-brand-300">JWT-protected · Argon2id-hashed password</dd>
          </div>
        </dl>
      </section>

      <section className="mb-6 grid gap-4 sm:grid-cols-3" aria-label="Scanning statistics">
        <StatCard icon={Radar} label="Total scans" value={stats?.total_scans != null ? String(stats.total_scans) : '—'} />
        <StatCard
          icon={Activity}
          badgeClassName="bg-accent-500/10 ring-1 ring-accent-500/30"
          iconClassName="h-5 w-5 text-accent-400"
          label="Average score"
          value={average.text}
          valueClassName={average.className}
        />
        <StatCard
          icon={Award}
          badgeClassName="bg-white/10 ring-1 ring-white/20"
          iconClassName="h-5 w-5 text-white"
          label="Best score"
          value={best.text}
          valueClassName={best.className}
        />
      </section>

      <section className="card border-brand-500/20 bg-brand-500/[0.04] p-6" aria-label="Usage policy">
        <h2 className="font-display font-semibold text-white">Responsible use policy</h2>
        <p className="mt-2 text-sm leading-relaxed text-zinc-400">
          SecureScan is a defensive tool. It sends a small number of read-only, unauthenticated requests —
          the same a browser makes. It never performs exploitation, brute forcing, credential attacks or
          intrusive testing. Only scan websites you own or have explicit permission to test.
        </p>
        <Link to="/education" className="mt-3 inline-block text-sm font-semibold text-brand-400 hover:text-brand-300">
          Learn more in Security Education →
        </Link>
      </section>
    </div>
  )
}

export default function ProfilePage() {
  return (
    <ProtectedRoute>
      <ProfileContent />
    </ProtectedRoute>
  )
}
