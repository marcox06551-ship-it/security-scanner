import { useCallback, useEffect, useState } from 'react'
import { deleteTarget, fetchTargets } from '../services/targets'
import type { TargetListResponse } from '../types/api'

interface TargetsState {
  data: TargetListResponse | null
  loading: boolean
  error: string | null
  reload: () => void
  remove: (id: number) => Promise<void>
}

/** Loads the caller's targets with search, loading, error and delete handling. */
export function useTargets(search = ''): TargetsState {
  const [data, setData] = useState<TargetListResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(
    (signal?: AbortSignal) => {
      setLoading(true)
      setError(null)
      fetchTargets(search)
        .then((result) => {
          if (!signal?.aborted) setData(result)
        })
        .catch((err: unknown) => {
          if (!signal?.aborted) {
            setError(err instanceof Error ? err.message : 'Could not load targets.')
          }
        })
        .finally(() => {
          if (!signal?.aborted) setLoading(false)
        })
    },
    [search],
  )

  useEffect(() => {
    const controller = new AbortController()
    load(controller.signal)
    return () => controller.abort()
  }, [load])

  const reload = useCallback(() => {
    load()
  }, [load])

  const remove = useCallback(
    async (id: number) => {
      await deleteTarget(id)
      reload()
    },
    [reload],
  )

  return { data, loading, error, reload, remove }
}
