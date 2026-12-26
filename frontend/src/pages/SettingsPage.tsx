import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { CalendarDays, Database, LogOut, Mail, Server, ShieldCheck, User as UserIcon } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import ProtectedRoute from '../components/ProtectedRoute'
import { Button } from '../components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card'
import { ErrorState, LoadingState } from '../components/ui/alert'
import { useAuth } from '../context/AuthContext'
import { fetchHealth } from '../lib/api'
import type { HealthInfo } from '../types/api'

function InfoRow({ icon: Icon, label, value }: { icon: LucideIcon; label: string; value: string }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-white/[0.06] bg-white/[0.02] p-4">
      <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-brand-500/10 text-brand-400 ring-1 ring-brand-500/25">
        <Icon className="h-4 w-4" aria-hidden />
      </span>
      <div className="min-w-0">
        <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">{label}</p>
        <p className="mt-0.5 truncate text-sm font-medium text-zinc-100">{value}</p>
      </div>
    </div>
  )
}

function SettingsContent() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [health, setHealth] = useState<HealthInfo | null>(null)
  const [healthLoading, setHealthLoading] = useState(true)
  const [healthError, setHealthError] = useState<string | null>(null)
  const [loggingOut, setLoggingOut] = useState(false)

  const loadHealth = () => {
    setHealthLoading(true)
    setHealthError(null)
    fetchHealth()
      .then(setHealth)
      .catch((err: unknown) => {
        setHealthError(err instanceof Error ? err.message : 'Could not reach the backend.')
      })
      .finally(() => setHealthLoading(false))
  }

  useEffect(() => {
    loadHealth()
  }, [])

  const memberSince = user ? new Date(user.created_at) : null

  const handleLogout = async () => {
    setLoggingOut(true)
    try {
      await logout()
      navigate('/login', { replace: true })
    } finally {
      setLoggingOut(false)
    }
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
      <header className="mb-6">
        <h1 className="font-display text-2xl font-bold text-white sm:text-3xl">Settings</h1>
        <p className="mt-1 text-sm text-[#A1A1AA]">Your account, session security and platform status.</p>
      </header>

      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Account</CardTitle>
          <CardDescription>Profile details for the signed-in user.</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-2">
          <InfoRow
            icon={UserIcon}
            label="Name"
            value={user?.full_name || 'Not provided'}
          />
          <InfoRow icon={Mail} label="Email" value={user?.email ?? '—'} />
          <InfoRow
            icon={CalendarDays}
            label="Member since"
            value={
              memberSince && !Number.isNaN(memberSince.getTime())
                ? memberSince.toLocaleDateString()
                : '—'
            }
          />
          <InfoRow icon={ShieldCheck} label="Account status" value={user?.disabled ? 'Disabled' : 'Active'} />
        </CardContent>
      </Card>

      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Session security</CardTitle>
          <CardDescription>How this platform protects your account.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <ul className="space-y-2 text-sm text-[#A1A1AA]">
            <li className="flex items-start gap-2">
              <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-brand-500" aria-hidden />
              Passwords are hashed with Argon2id and never stored in plain text.
            </li>
            <li className="flex items-start gap-2">
              <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-brand-500" aria-hidden />
              Sessions use short-lived JWT access tokens with refresh tokens.
            </li>
            <li className="flex items-start gap-2">
              <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-brand-500" aria-hidden />
              Logging out revokes your tokens on the server.
            </li>
          </ul>
          <Button type="button" variant="destructive" onClick={() => void handleLogout()} disabled={loggingOut}>
            <LogOut className="h-4 w-4" aria-hidden />
            {loggingOut ? 'Logging out…' : 'Log out of this session'}
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Platform status</CardTitle>
          <CardDescription>Live values reported by the backend health endpoint.</CardDescription>
        </CardHeader>
        <CardContent>
          {healthLoading ? (
            <LoadingState label="Checking backend status" />
          ) : healthError ? (
            <ErrorState title="Backend unavailable" message={healthError} onRetry={loadHealth} />
          ) : health ? (
            <div className="grid gap-3 sm:grid-cols-2">
              <InfoRow icon={Server} label="API version" value={health.version} />
              <InfoRow icon={Server} label="Environment" value={health.environment} />
              <InfoRow icon={Database} label="Database" value={health.database} />
              <InfoRow icon={ShieldCheck} label="Status" value={health.status === 'ok' ? 'Operational' : health.status} />
            </div>
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}

export default function SettingsPage() {
  return (
    <ProtectedRoute>
      <SettingsContent />
    </ProtectedRoute>
  )
}
