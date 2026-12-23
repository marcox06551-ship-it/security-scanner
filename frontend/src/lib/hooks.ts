import { useCallback, useEffect, useRef, useState } from 'react'
import { deleteScan, fetchScans } from './api'
import type { ScanListResponse } from '../types/api'

/** Debounced history search: skips empty queries (initial load handles those). */
export function useDebouncedSearch(load: (query: string) => void, initialQuery = ''): [string, (value: string) => void] {
  const [search, setSearch] = useState(initialQuery)

  useEffect(() => {
    if (search === '') return
    const handle = setTimeout(() => load(search), 300)
    return () => clearTimeout(handle)
  }, [search, load])

  return [search, setSearch]
}

interface ScanManager {
  data: ScanListResponse | null
  loading: boolean
  deletingId: number | null
  load: (query: string) => void
  handleDelete: (id: number) => Promise<void>
}

/**
 * Recent-scans list state shared by Dashboard (fixed 6 rows, silent errors)
 * and History (searchable, loading flag, user-facing empty states).
 */
export function useScanManager(options: { limit?: number; initialQuery?: string; loadingFlag?: boolean } = {}): ScanManager {
  const { limit = 50, initialQuery = '', loadingFlag = true } = options
  const [data, setData] = useState<ScanListResponse | null>(null)
  const [loading, setLoading] = useState(loadingFlag)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const lastQueryRef = useRef(initialQuery)

  const load = useCallback(
    (query: string) => {
      lastQueryRef.current = query
      if (loadingFlag) setLoading(true)
      fetchScans(query, 0, limit)
        .then(setData)
        .catch(() => setData({ items: [], total: 0 }))
        .finally(() => {
          if (loadingFlag) setLoading(false)
        })
    },
    [limit, loadingFlag],
  )

  useEffect(() => {
    load(initialQuery)
  }, [load, initialQuery])

  const handleDelete = useCallback(
    async (id: number) => {
      setDeletingId(id)
      try {
        await deleteScan(id)
      } catch {
        /* row stays; error surfaced on next load */
      } finally {
        load(lastQueryRef.current)
        setDeletingId(null)
      }
    },
    [load],
  )

  return { data, loading, deletingId, load, handleDelete }
}
