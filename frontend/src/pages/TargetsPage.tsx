import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { CheckCircle2, Plus, Search } from 'lucide-react'
import ProtectedRoute from '../components/ProtectedRoute'
import { Button } from '../components/ui/button'
import { Input } from '../components/ui/input'
import TargetList from '../features/targets/TargetList'
import { useTargets } from '../hooks/useTargets'
import type { Target } from '../types/api'

function TargetsContent() {
  const location = useLocation()
  const notice = (location.state as { notice?: string } | null)?.notice ?? null
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 300)
    return () => clearTimeout(timer)
  }, [search])

  const { data, loading, error, reload, remove } = useTargets(debouncedSearch)

  const handleDelete = async (target: Target) => {
    setDeletingId(target.id)
    setDeleteError(null)
    try {
      await remove(target.id)
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : 'Could not delete the target.')
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-white sm:text-3xl">Targets</h1>
          <p className="mt-1 text-sm text-[#A1A1AA]">
            {data
              ? `${data.total} registered target${data.total === 1 ? '' : 's'} — visible only to you.`
              : 'Websites you are authorized to assess.'}
          </p>
        </div>
        <Button asChild>
          <Link to="/targets/new">
            <Plus className="h-4 w-4" aria-hidden />
            Add target
          </Link>
        </Button>
      </header>

      {notice && (
        <div
          role="status"
          className="mb-5 flex items-center gap-2 rounded-xl border border-emerald-500/25 bg-emerald-500/[0.06] px-4 py-3 text-sm text-emerald-200"
        >
          <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden />
          {notice}
        </div>
      )}

      <div className="mb-5 flex items-center gap-2.5 rounded-xl border border-white/10 bg-surface-800/70 px-4 py-3 focus-within:border-brand-500/50">
        <Search className="h-4 w-4 shrink-0 text-zinc-400" aria-hidden />
        <Input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search by hostname, name or URL…"
          aria-label="Search targets"
          className="h-auto border-0 bg-transparent p-0 focus:border-0"
        />
      </div>

      <TargetList
        data={data}
        loading={loading}
        error={error}
        search={debouncedSearch}
        deletingId={deletingId}
        deleteError={deleteError}
        onRetry={reload}
        onDelete={(target) => void handleDelete(target)}
      />
    </div>
  )
}

export default function TargetsPage() {
  return (
    <ProtectedRoute>
      <TargetsContent />
    </ProtectedRoute>
  )
}
