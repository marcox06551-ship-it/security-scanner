import { useCallback, useEffect, useState } from 'react'
import { fetchDashboardStats } from '../services/dashboard'
import type { DashboardStats } from '../types/api'

interface DashboardState {
  data: DashboardStats | null
  loading: boolean
  error: string | null
  reload: () => void
}

/** Loads the real dashboard metrics with loading + error states. */
export function useDashboardStats(): DashboardState {
  const [data, setData] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    fetchDashboardStats()
      .then((stats) => {
        if (!cancelled) setData(stats)
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load dashboard data.')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => load(), [load])

  const reload = useCallback(() => {
    load()
  }, [load])

  return { data, loading, error, reload }
}
