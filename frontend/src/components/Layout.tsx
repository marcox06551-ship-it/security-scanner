import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'motion/react'
import {
  BookOpen,
  Crosshair,
  History as HistoryIcon,
  LayoutDashboard,
  LogOut,
  Menu,
  PlusCircle,
  Radar,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { cn } from '../lib/utils'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/targets', label: 'Targets', icon: Crosshair },
  { to: '/targets/new', label: 'Add Target', icon: PlusCircle },
  { to: '/scan', label: 'Quick Scan', icon: Radar },
  { to: '/history', label: 'History', icon: HistoryIcon },
  { to: '/education', label: 'Learn', icon: BookOpen },
  { to: '/settings', label: 'Settings', icon: Settings },
]

function Brand() {
  return (
    <Link to="/" className="flex items-center gap-2.5" aria-label="SecureScan home">
      <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-500/15 ring-1 ring-brand-500/40">
        <ShieldCheck className="h-5 w-5 text-brand-400" aria-hidden />
      </span>
      <span className="font-display text-lg font-bold tracking-tight text-white">
        Secure<span className="text-brand-400">Scan</span>
      </span>
    </Link>
  )
}

function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="flex flex-col gap-1" aria-label="Dashboard navigation">
      {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === '/targets'}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              'group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors',
              isActive
                ? 'bg-brand-500/10 text-white ring-1 ring-brand-500/25'
                : 'text-[#A1A1AA] hover:bg-white/[0.04] hover:text-white',
            )
          }
        >
          {({ isActive }) => (
            <>
              <span
                className={cn(
                  'absolute left-0 top-1/2 h-5 w-0.5 -translate-y-1/2 rounded-full bg-brand-500 transition-opacity',
                  isActive ? 'opacity-100' : 'opacity-0',
                )}
                aria-hidden
              />
              <Icon className={cn('h-4 w-4 shrink-0', isActive ? 'text-brand-400' : 'text-zinc-500 group-hover:text-zinc-300')} aria-hidden />
              {label}
            </>
          )}
        </NavLink>
      ))}
    </nav>
  )
}

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    setMenuOpen(false)
  }, [location.pathname])

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  const initials = (user?.full_name || user?.email || '?').charAt(0).toUpperCase()

  return (
    <div className="flex min-h-screen bg-surface-950 text-[#A1A1AA]">
      {/* Desktop sidebar */}
      {user && (
        <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-white/[0.08] bg-surface-900/60 px-4 py-5 lg:flex">
          <div className="px-2">
            <Brand />
          </div>
          <div className="mt-8 flex-1">
            <SidebarNav />
          </div>
          <div className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-3">
            <p className="text-[11px] uppercase tracking-wider text-zinc-500">Defensive checks only</p>
            <p className="mt-1 text-xs leading-relaxed text-[#A1A1AA]">
              Only scan sites you own or have permission to test.
            </p>
          </div>
        </aside>
      )}

      {/* Mobile drawer */}
      <AnimatePresence>
        {user && menuOpen && (
          <motion.div
            className="fixed inset-0 z-50 lg:hidden"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <div
              className="absolute inset-0 bg-black/70 backdrop-blur-sm"
              onClick={() => setMenuOpen(false)}
              aria-hidden
            />
            <motion.aside
              className="absolute left-0 top-0 flex h-full w-72 flex-col border-r border-white/[0.08] bg-surface-900 px-4 py-5"
              initial={{ x: -280 }}
              animate={{ x: 0 }}
              exit={{ x: -280 }}
              transition={{ type: 'spring', stiffness: 320, damping: 32 }}
              role="dialog"
              aria-label="Navigation menu"
            >
              <div className="flex items-center justify-between px-2">
                <Brand />
                <button
                  type="button"
                  onClick={() => setMenuOpen(false)}
                  className="rounded-lg p-2 text-zinc-400 hover:bg-white/5 hover:text-white"
                  aria-label="Close menu"
                >
                  <X className="h-5 w-5" aria-hidden />
                </button>
              </div>
              <div className="mt-8 flex-1">
                <SidebarNav onNavigate={() => setMenuOpen(false)} />
              </div>
              <button
                type="button"
                onClick={() => void handleLogout()}
                className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-brand-300 hover:bg-brand-500/10"
              >
                <LogOut className="h-4 w-4" aria-hidden />
                Log out
              </button>
            </motion.aside>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top navigation */}
        <header className="sticky top-0 z-40 border-b border-white/[0.08] bg-surface-950/85 backdrop-blur">
          <div className="flex h-16 items-center justify-between gap-3 px-4 sm:px-6">
            <div className="flex items-center gap-3">
              {user && (
                <button
                  type="button"
                  className="rounded-lg p-2 text-zinc-300 hover:bg-white/5 hover:text-white lg:hidden"
                  onClick={() => setMenuOpen(true)}
                  aria-label="Open navigation menu"
                  aria-expanded={menuOpen}
                >
                  <Menu className="h-5 w-5" aria-hidden />
                </button>
              )}
              <div className="lg:hidden">
                <Brand />
              </div>
              {user && (
                <Link
                  to="/targets/new"
                  className="hidden items-center gap-2 rounded-lg border border-white/10 px-3 py-1.5 text-xs font-semibold text-zinc-200 transition-colors hover:border-brand-500/40 hover:text-white sm:inline-flex"
                >
                  <PlusCircle className="h-3.5 w-3.5 text-brand-400" aria-hidden />
                  Add Target
                </Link>
              )}
            </div>

            {user ? (
              <div className="flex items-center gap-2 sm:gap-3">
                <div className="hidden items-center gap-2.5 rounded-full border border-white/[0.08] bg-white/[0.03] py-1 pl-1 pr-3 sm:flex">
                  <span className="grid h-7 w-7 place-items-center rounded-full bg-brand-500/15 text-xs font-bold text-brand-300 ring-1 ring-brand-500/30">
                    {initials}
                  </span>
                  <span className="max-w-[160px] truncate text-xs text-zinc-300">{user.email}</span>
                </div>
                <button
                  type="button"
                  onClick={() => void handleLogout()}
                  className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-zinc-300 transition-colors hover:bg-white/5 hover:text-brand-300"
                >
                  <LogOut className="h-4 w-4" aria-hidden />
                  <span className="hidden sm:inline">Log out</span>
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  to="/login"
                  className="rounded-lg px-4 py-2 text-sm text-zinc-200 hover:bg-white/5 hover:text-white"
                >
                  Log in
                </Link>
                <Link
                  to="/register"
                  className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-semibold text-surface-950 transition-colors hover:bg-brand-400"
                >
                  Get started
                </Link>
              </div>
            )}
          </div>
        </header>

        <motion.main
          key={location.pathname.startsWith('/scan') ? '/scan' : location.pathname}
          className="flex-1"
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.22, ease: 'easeOut' }}
        >
          <Outlet />
        </motion.main>

        <footer className="border-t border-white/[0.08] py-6">
          <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 text-xs text-zinc-500 sm:flex-row sm:px-6">
            <p>SecureScan — defensive security checks only. Never intrusive, never exploitative.</p>
            <p>Only scan websites you own or have permission to test.</p>
          </div>
        </footer>
      </div>
    </div>
  )
}
