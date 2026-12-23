import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { LockKeyhole, LogIn, Mail } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { AuthError, AuthField, AuthShell, AuthSubmitButton, runAuthSubmit } from '../components/auth'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from ?? '/dashboard'

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = (event: FormEvent) =>
    runAuthSubmit({
      event,
      submitting,
      setSubmitting,
      setError,
      action: async () => {
        await login(email.trim(), password)
        navigate(from, { replace: true })
      },
      fallbackError: 'Login failed. Please try again.',
    })

  return (
    <AuthShell
      icon={LockKeyhole}
      title="Welcome back"
      subtitle="Log in to run scans and view your history."
      footer={
        <p className="mt-6 text-center text-sm text-zinc-400">
          New to SecureScan?{' '}
          <Link to="/signup" className="font-semibold text-brand-400 hover:text-brand-300">
            Create an account
          </Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <AuthField
          id="email"
          label="Email"
          icon={Mail}
          type="email"
          value={email}
          onChange={setEmail}
          placeholder="you@company.com"
          autoComplete="email"
          required
        />
        <AuthField
          id="password"
          label="Password"
          icon={LockKeyhole}
          type="password"
          value={password}
          onChange={setPassword}
          placeholder="••••••••"
          autoComplete="current-password"
          required
        />
        <AuthError error={error} />
        <AuthSubmitButton pending={submitting} pendingLabel="Signing in…" label="Log in" icon={LogIn} />
      </form>
    </AuthShell>
  )
}
