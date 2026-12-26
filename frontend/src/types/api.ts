export type Status = 'PASS' | 'WARNING' | 'FAIL' | 'INFO' | 'MISSING' | 'ERROR'
export type Rating = 'Excellent' | 'Good' | 'Needs Improvement' | 'High Risk'
export type Priority = 'high' | 'medium' | 'low'

export interface User {
  id: number
  email: string
  full_name: string | null
  disabled: boolean
  created_at: string
}

export interface TLSInfo {
  status: Status
  issuer: string | null
  subject: string | null
  valid_from: string | null
  valid_until: string | null
  days_until_expiry: number | null
  tls_version: string | null
  error: string | null
}

export interface HeaderCheck {
  header: string
  status: Status
  value: string | null
  detail: string
  recommendation: string | null
}

export interface HeadersResult {
  status: Status
  checks: HeaderCheck[]
  present_count: number
  total_count: number
}

export interface CookieCheck {
  cookie_name: string
  secure: Status
  http_only: Status
  same_site: Status
  same_site_value: string | null
  detail: string
  recommendation: string | null
}

export interface CookieCheckSummary {
  status: Status
  secure: Status
  http_only: Status
  same_site: Status
  cookies: CookieCheck[]
  detail: string
}

export interface RedirectHop {
  url: string
  status_code: number | null
  location: string | null
}

export interface RedirectResult {
  status: Status
  redirected: boolean
  final_url: string
  hop_count: number
  hops: RedirectHop[]
  detail: string
}

export interface HTTPSResult {
  status: Status
  uses_https: boolean
  http_to_https_redirect: boolean
  certificate?: TLSInfo | null
  detail: string
}

export interface HTTPAnalysis {
  final_status_code: number | null
  response_time_ms: number | null
  server: string | null
  content_type: string | null
  content_length_bytes: number | null
  response_headers: Record<string, string>
  body_preview: string | null
}

export interface Recommendation {
  priority: Priority
  title: string
  description: string
  check: string | null
}

export interface ScanReport {
  id: number | null
  url: string
  normalized_url: string
  hostname: string
  security_score: number
  rating: Rating
  https: HTTPSResult
  ssl_tls: TLSInfo
  headers: HeadersResult
  cookies: CookieCheckSummary
  redirects: RedirectResult
  http_analysis: HTTPAnalysis
  recommendations: Recommendation[]
  scan_time: string
  scan_duration_ms: number
}

export interface ScanListItem {
  id: number
  url: string
  hostname: string
  security_score: number
  rating: string
  https_status: string | null
  headers_status: string | null
  cookies_status: string | null
  tls_status: string | null
  response_time_ms: number | null
  created_at: string
  error: string | null
}

export interface ScanListResponse {
  items: ScanListItem[]
  total: number
}

export interface ScanStats {
  total_scans: number
  average_score: number | null
  best_score: number | null
}

export interface AssistantAnswer {
  answer: string
  provider: string
  disclaimer: string
}

/* ------------------------------------------------------------------ */
/* Phase 1: targets, audit logs, dashboard                             */
/* ------------------------------------------------------------------ */

export interface TargetScope {
  id: number
  scope_type: 'domain' | 'path' | string
  value: string
  created_at: string
}

export interface Target {
  id: number
  name: string
  url: string
  normalized_url: string
  hostname: string
  scheme: string
  port: number | null
  path: string
  description: string | null
  created_at: string
  updated_at: string
  scopes: TargetScope[]
}

export interface TargetListResponse {
  items: Target[]
  total: number
  limit: number
  offset: number
}

export interface TargetCreatePayload {
  url: string
  name?: string | null
  description?: string | null
  scope_paths?: string[]
}

export interface AuditLogEntry {
  id: number
  action: string
  resource_type: string | null
  resource_id: string | null
  ip_address: string | null
  details: Record<string, unknown> | null
  created_at: string
}

export interface AuditLogListResponse {
  items: AuditLogEntry[]
  total: number
}

export interface DashboardStats {
  target_count: number
  scan_count: number
  finding_count: number
  last_scan_at: string | null
  recent_scans: ScanListItem[]
  recent_activity: AuditLogEntry[]
}

export interface HealthInfo {
  status: string
  version: string
  environment: string
  database: string
  time: string
}
