import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Crosshair, Globe, Loader2, Trash2 } from 'lucide-react'
import { Badge } from '../../components/ui/badge'
import { Button } from '../../components/ui/button'
import { EmptyState, ErrorState } from '../../components/ui/alert'
import { Skeleton } from '../../components/ui/skeleton'
import { formatDateTime, relativeDate } from '../../lib/format'
import type { Target, TargetListResponse } from '../../types/api'

interface TargetListProps {
  data: TargetListResponse | null
  loading: boolean
  error: string | null
  search: string
  deletingId: number | null
  deleteError: string | null
  onRetry: () => void
  onDelete: (target: Target) => void
}

export default function TargetList({
  data,
  loading,
  error,
  search,
  deletingId,
  deleteError,
  onRetry,
  onDelete,
}: TargetListProps) {
  const [confirmId, setConfirmId] = useState<number | null>(null)

  if (loading && !data) {
    return (
      <div className="space-y-3" aria-label="Loading targets">
        {[0, 1, 2].map((key) => (
          <Skeleton key={key} className="h-24 rounded-2xl" />
        ))}
      </div>
    )
  }

  if (error) {
    return <ErrorState title="Targets could not be loaded" message={error} onRetry={onRetry} />
  }

  if (!data || data.items.length === 0) {
    return (
      <div className="rounded-2xl border border-white/[0.08] bg-white/[0.03]">
        <EmptyState
          icon={<Crosshair className="h-5 w-5" aria-hidden />}
          title={search ? `No targets match “${search}”` : 'No targets registered yet'}
          description={
            search
              ? 'Try a different hostname or clear the search.'
              : 'Register a website you own or are authorized to test. Registering a target does not start a scan.'
          }
          action={
            !search ? (
              <Button asChild>
                <Link to="/targets/new">Add your first target</Link>
              </Button>
            ) : undefined
          }
        />
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {deleteError && <ErrorState title="Delete failed" message={deleteError} />}
      {data.items.map((target) => (
        <article
          key={target.id}
          className="rounded-2xl border border-white/[0.08] bg-white/[0.03] p-5 transition-colors hover:border-white/[0.14]"
        >
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex min-w-0 items-start gap-3">
              <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-500/10 text-brand-400 ring-1 ring-brand-500/25">
                <Globe className="h-5 w-5" aria-hidden />
              </span>
              <div className="min-w-0">
                <h2 className="truncate font-display text-base font-semibold text-white">{target.name}</h2>
                <p className="mt-0.5 truncate text-sm text-zinc-400" title={target.normalized_url}>
                  {target.normalized_url}
                </p>
                {target.description && (
                  <p className="mt-1 text-xs text-[#A1A1AA]">{target.description}</p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2">
              {confirmId === target.id ? (
                <>
                  <Button
                    type="button"
                    variant="destructive"
                    size="sm"
                    disabled={deletingId === target.id}
                    onClick={() => {
                      setConfirmId(null)
                      onDelete(target)
                    }}
                  >
                    {deletingId === target.id ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />
                    ) : (
                      <Trash2 className="h-3.5 w-3.5" aria-hidden />
                    )}
                    Confirm delete
                  </Button>
                  <Button type="button" variant="ghost" size="sm" onClick={() => setConfirmId(null)}>
                    Cancel
                  </Button>
                </>
              ) : (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setConfirmId(target.id)}
                  aria-label={`Delete target ${target.hostname}`}
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden />
                  Delete
                </Button>
              )}
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-white/[0.06] pt-3 text-xs text-zinc-500">
            <span>
              Added {relativeDate(target.created_at)} · {formatDateTime(target.created_at)}
            </span>
            <span className="flex flex-wrap items-center gap-1.5">
              <span className="text-zinc-500">Scopes:</span>
              {target.scopes.length === 0 ? (
                <span>none</span>
              ) : (
                target.scopes.map((scope) => (
                  <Badge key={scope.id} variant="secondary">
                    {scope.scope_type}: {scope.value}
                  </Badge>
                ))
              )}
            </span>
          </div>
        </article>
      ))}
    </div>
  )
}
