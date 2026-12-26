import { api } from '../lib/api'
import type { DashboardStats } from '../types/api'

/** Real, user-scoped dashboard metrics from the backend. */
export async function fetchDashboardStats(): Promise<DashboardStats> {
  return api<DashboardStats>('/dashboard/stats')
}
