import type {
  AssistantAnswer,
  HealthInfo,
  ScanListResponse,
  ScanReport,
  ScanStats,
  User,
} from '../types/api'

// `/api` is proxied to the local backend in dev/Docker. When the frontend is hosted
// elsewhere (e.g. GitHub Pages), point VITE_API_BASE_URL at the deployed backend.
const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/+$/, '')
const ACCESS_TOKEN_KEY = 'securescan.access_token'
const REFRESH_TOKEN_KEY = 'securescan.refresh_token'

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export const tokenStore = {
  access: () => localStorage.getItem(ACCESS_TOKEN_KEY),
  refresh: () => localStorage.getItem(REFRESH_TOKEN_KEY),
  save(access: string, refresh: string) {
    localStorage.setItem(ACCESS_TOKEN_KEY, access)
    localStorage.setItem(REFRESH_TOKEN_KEY, refresh)
  },
  clear() {
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)
  },
}

async function parseError(response: Response): Promise<string> {
  try {
    const body = await response.json()
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail)) {
      return body.detail.map((d: { msg?: string }) => d.msg ?? JSON.stringify(d)).join('; ')
    }
  } catch {
    /* non-JSON error body */
  }
  return `Request failed (HTTP ${response.status})`
}

/** Fetch wrapper: attaches JWT, retries once through /auth/refresh on 401. */
export async function api<T>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set('Content-Type', 'application/json')
  const token = tokenStore.access()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers })

  if (response.status === 401 && retry && tokenStore.refresh()) {
    const refreshed = await fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: tokenStore.refresh() }),
    })
    if (refreshed.ok) {
      const pair = await refreshed.json()
      tokenStore.save(pair.access_token, pair.refresh_token)
      return api<T>(path, options, false)
    }
    tokenStore.clear()
  }

  if (!response.ok) {
    throw new ApiError(await parseError(response), response.status)
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export interface AuthResult {
  user: User
}

export async function signup(email: string, password: string, fullName?: string): Promise<AuthResult> {
  await api<unknown>('/auth/signup', {
    method: 'POST',
    body: JSON.stringify({ email, password, full_name: fullName || null }),
  })
  return login(email, password)
}

export async function login(email: string, password: string): Promise<AuthResult> {
  const pair = await api<{ access_token: string; refresh_token: string }>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  tokenStore.save(pair.access_token, pair.refresh_token)
  const user = await api<User>('/auth/me')
  return { user }
}

/**
 * Server-side logout: revokes the access + refresh tokens, then clears local
 * tokens. Local tokens are cleared even if the network call fails.
 */
export async function logout(): Promise<void> {
  const token = tokenStore.access()
  const refresh = tokenStore.refresh()
  if (token) {
    try {
      await fetch(`${API_BASE}/auth/logout`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ refresh_token: refresh }),
      })
    } catch {
      /* Offline: still clear local session below. */
    }
  }
  tokenStore.clear()
}

export async function fetchMe(): Promise<User> {
  return api<User>('/auth/me')
}

export async function runScan(url: string): Promise<ScanReport> {
  return api<ScanReport>('/scan', { method: 'POST', body: JSON.stringify({ url }) })
}

export async function runAndSaveScan(url: string): Promise<ScanReport> {
  return api<ScanReport>('/scan/save', { method: 'POST', body: JSON.stringify({ url }) })
}

export async function fetchScans(search: string, offset = 0, limit = 50): Promise<ScanListResponse> {
  const params = new URLSearchParams({ offset: String(offset), limit: String(limit) })
  if (search.trim()) params.set('search', search.trim())
  return api<ScanListResponse>(`/scans?${params.toString()}`)
}

export async function fetchScan(id: number | string): Promise<ScanReport> {
  return api<ScanReport>(`/scans/${id}`)
}

export async function deleteScan(id: number): Promise<void> {
  await api<void>(`/scans/${id}`, { method: 'DELETE' })
}

export async function fetchStats(): Promise<ScanStats> {
  return api<ScanStats>('/scans/stats')
}

export async function askAssistant(question: string, scanId?: number | null): Promise<AssistantAnswer> {
  return api<AssistantAnswer>('/assistant/ask', {
    method: 'POST',
    body: JSON.stringify({ question, scan_id: scanId ?? null }),
  })
}

export type { HealthInfo }

export async function fetchHealth(): Promise<HealthInfo> {
  const response = await fetch(`${API_BASE}/health`)
  if (!response.ok) throw new ApiError('Health check failed.', response.status)
  return (await response.json()) as HealthInfo
}
