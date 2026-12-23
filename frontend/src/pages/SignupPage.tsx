import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LockKeyhole, Mail, ShieldCheck, User as UserIcon } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { AuthError, AuthField, AuthShell, AuthSubmitButton, runAuthSubmit } from '../components/auth'

export default function SignupPage() {
  const { signup } = useAuth()
  const navigate = useNavigate()

  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const passwordNotes = useMemo(() => {
    return {
      length: password.length >= 8,
      letters: /[A-Za-z]/.test(password),
      numbers: /\d/.test(password),
    }
  }, [password])

  const passwordValid = passwordNotes.length && passwordNotes.letters && passwordNotes.numbers

  const handleSubmit = (event: FormEvent) =>
    runAuthSubmit({
      event,
      submitting,
      setSubmitting,
      setError,
      validate: () => {
        if (!passwordValid) {
          setError('Password must be at least 8 characters with letters and numbers.')
          return false
        }
        return true
      },
      action: async () => {
        await signup(email.trim(), password, fullName.trim() || undefined)
        navigate('/dashboard', { replace: true })
      },
      fallbackError: 'Signup failed. Please try again.',
    })

  return (
    <AuthShell
      icon={ShieldCheck}
      title="Create your account"
      subtitle="Start scanning in under a minute."
      footer={
        <p className="mt-6 text-center text-sm text-zinc-400">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-brand-400 hover:text-brand-300">
            Log in
          </Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <AuthField
          id="fullName"
          label="Name"
          labelHint="(optional)"
          icon={UserIcon}
          type="text"
          value={fullName}
          onChange={setFullName}
          placeholder="Ada Lovelace"
          autoComplete="name"
          maxLength={120}
        />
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
        <div>
          <AuthField
            id="password"
            label="Password"
            icon={LockKeyhole}
            type="password"
            value={password}
            onChange={setPassword}
            placeholder="At least 8 characters"
            autoComplete="new-password"
            required
          />
          <ul className="mt-2 flex flex-wrap gap-2 text-[11px]" aria-live="polite">
            <li className={`rounded-full px-2 py-0.5 ${passwordNotes.length ? 'bg-brand-500/10 text-brand-300' : 'bg-white/5 text-zinc-400'}`}>
              8+ characters
            </li>
            <li className={`rounded-full px-2 py-0.5 ${passwordNotes.letters ? 'bg-brand-500/10 text-brand-300' : 'bg-white/5 text-zinc-400'}`}>
              letters
            </li>
            <li className={`rounded-full px-2 py-0.5 ${passwordNotes.numbers ? 'bg-brand-500/10 text-brand-300' : 'bg-white/5 text-zinc-400'}`}>
              numbers
            </li>
          </ul>
        </div>
        <AuthError error={error} />
        <AuthSubmitButton pending={submitting} pendingLabel="Creating account…" label="Create account" icon={ShieldCheck} />
      </form>
    </AuthShell>
  )
}
