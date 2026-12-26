import { api } from '../lib/api'
import type { AuditLogListResponse } from '../types/api'

export async function fetchAuditLogs(offset = 0, limit = 20): Promise<AuditLogListResponse> {
  return api<AuditLogListResponse>(`/audit-logs?offset=${offset}&limit=${limit}`)
}
