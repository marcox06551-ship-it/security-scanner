import { api } from '../lib/api'
import type { Target, TargetCreatePayload, TargetListResponse } from '../types/api'

export async function fetchTargets(
  search = '',
  offset = 0,
  limit = 50,
): Promise<TargetListResponse> {
  const params = new URLSearchParams({ offset: String(offset), limit: String(limit) })
  if (search.trim()) params.set('search', search.trim())
  return api<TargetListResponse>(`/targets?${params.toString()}`)
}

export async function fetchTarget(id: number | string): Promise<Target> {
  return api<Target>(`/targets/${id}`)
}

export async function createTarget(payload: TargetCreatePayload): Promise<Target> {
  return api<Target>('/targets', { method: 'POST', body: JSON.stringify(payload) })
}

export async function deleteTarget(id: number): Promise<void> {
  await api<void>(`/targets/${id}`, { method: 'DELETE' })
}
