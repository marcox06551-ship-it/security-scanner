import { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { ShieldCheck, Menu, X, LogOut, History, BookOpen, User as UserIcon, LayoutDashboard } from 'lucide-react'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/history', label: 'History', icon: History },
  { to: '/education', label: 'Learn', icon: BookOpen },
  { to: '/profile', label: 'Profile', icon: UserIcon },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <div className="flex min-h-screen flex-col bg-surface-950 text-zinc-100">
      <header className="sticky top-0 z-40 border-b border-white/5 bg-surface-950/85 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5" aria-label="SecureScan home">
            <span className="grid h-9 w-9 place-items-center rounded-lg bg-brand-500/15 ring-1 ring-brand-500/40">
              <ShieldCheck className="h-5 w-5 text-brand-400" aria-hidden />
            </span>
            <span className="font-display text-lg font-bold tracking-tight text-white">
              Secure<span className="text-brand-400">Scan</span>
            </span>
          </Link>

          {user && (
            <nav className="hidden items-center gap-1 md:flex" aria-label="Main navigation">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) =>
                    `flex items-center gap-2 rounded-lg px-3 py-2 text-sm transition-colors ${
                      isActive ? 'bg-white/10 text-white' : 'text-zinc-300 hover:bg-white/5 hover:text-white'
                    }`
                  }
                >
                  <Icon className="h-4 w-4" aria-hidden />
                  {label}
                </NavLink>
              ))}
              <button
                onClick={handleLogout}
                className="ml-2 flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-zinc-300 transition-colors hover:bg-white/5 hover:text-red-300"
              >
                <LogOut className="h-4 w-4" aria-hidden />
                Logout
              </button>
            </nav>
          )}

          {!user && (
            <div className="hidden items-center gap-2 md:flex">
              <Link to="/login" className="rounded-lg px-4 py-2 text-sm text-zinc-200 hover:bg-white/5 hover:text-white">
                Log in
              </Link>
              <Link
                to="/signup"
                className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-semibold text-surface-950 transition-colors hover:bg-brand-400"
              >
                Get started
              </Link>
            </div>
          )}

          <button
            className="rounded-lg p-2 text-zinc-200 hover:bg-white/5 md:hidden"
            onClick={() => setMenuOpen((open) => !open)}
            aria-expanded={menuOpen}
            aria-label="Toggle navigation menu"
          >
            {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {menuOpen && (
          <nav className="border-t border-white/5 px-4 py-3 md:hidden" aria-label="Mobile navigation">
            {user ? (
              <div className="flex flex-col gap-1">
                {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    onClick={() => setMenuOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${
                        isActive ? 'bg-white/10 text-white' : 'text-zinc-300'
                      }`
                    }
                  >
                    <Icon className="h-4 w-4" aria-hidden />
                    {label}
                  </NavLink>
                ))}
                <button
                  onClick={handleLogout}
                  className="mt-1 flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-red-300"
                >
                  <LogOut className="h-4 w-4" aria-hidden />
                  Logout
                </button>
              </div>
            ) : (
              <div className="flex gap-2">
                <Link to="/login" className="flex-1 rounded-lg border border-white/10 px-4 py-2 text-center text-sm">
                  Log in
                </Link>
                <Link to="/signup" className="flex-1 rounded-lg bg-brand-500 px-4 py-2 text-center text-sm font-semibold text-surface-950">
                  Sign up
                </Link>
              </div>
            )}
          </nav>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-white/5 py-6">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 text-xs text-zinc-400 sm:flex-row sm:px-6">
          <p>SecureScan — defensive security checks only. Never intrusive, never exploitative.</p>
          <p>Only scan websites you own or have permission to test.</p>
        </div>
      </footer>
    </div>
  )
}
