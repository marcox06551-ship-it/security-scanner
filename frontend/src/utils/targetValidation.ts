/**
 * Client-side pre-validation for target URLs.
 * The backend re-validates authoritatively (including DNS checks); this only
 * gives fast feedback for the obvious unsafe inputs.
 */

export interface TargetUrlCheck {
  valid: boolean
  message?: string
}

const BLOCKED_HOSTS = new Set([
  'localhost',
  'metadata.google.internal',
  'metadata.goog',
  'instance-data',
])
const BLOCKED_SUFFIXES = [
  '.localhost',
  '.local',
  '.internal',
  '.lan',
  '.home',
  '.corp',
  '.intranet',
  '.localdomain',
]
const LABEL_RE = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/

function parseIPv4(host: string): number[] | null {
  const parts = host.split('.')
  if (parts.length !== 4) return null
  const octets: number[] = []
  for (const part of parts) {
    if (!/^\d{1,3}$/.test(part)) return null
    const value = Number(part)
    if (value < 0 || value > 255) return null
    octets.push(value)
  }
  return octets
}

function isBlockedIPv4(octets: number[]): boolean {
  const [a, b] = octets
  if (a === 0 || a === 10 || a === 127) return true
  if (a === 169 && b === 254) return true
  if (a === 172 && b >= 16 && b <= 31) return true
  if (a === 192 && b === 168) return true
  if (a === 100 && b >= 64 && b <= 127) return true
  if (a === 198 && (b === 18 || b === 19)) return true
  if (a >= 224) return true
  return false
}

function isBlockedIPv6(host: string): boolean {
  const normalized = host.replace(/^\[|\]$/g, '').toLowerCase()
  if (normalized === '::' || normalized === '::1') return true
  if (normalized.startsWith('fe80') || normalized.startsWith('fc') || normalized.startsWith('fd')) return true
  if (normalized.startsWith('ff')) return true
  if (normalized.startsWith('::ffff:')) {
    const mapped = normalized.slice('::ffff:'.length)
    const octets = parseIPv4(mapped)
    return octets ? isBlockedIPv4(octets) : true
  }
  return false
}

export function validateTargetUrlInput(raw: string): TargetUrlCheck {
  const value = raw.trim()
  if (!value) return { valid: false, message: 'Enter a target URL.' }
  if (value.length > 2048) return { valid: false, message: 'URL is too long.' }

  const candidate = value.includes('://') ? value : `https://${value}`

  let url: URL
  try {
    url = new URL(candidate)
  } catch {
    return { valid: false, message: 'The URL could not be parsed.' }
  }

  if (url.protocol !== 'http:' && url.protocol !== 'https:') {
    return { valid: false, message: 'Only http:// and https:// URLs are supported.' }
  }
  if (url.username || url.password) {
    return { valid: false, message: 'URLs with embedded credentials are not supported.' }
  }
  if (url.port && url.port !== '80' && url.port !== '443') {
    return { valid: false, message: 'Only standard web ports (80, 443) are allowed.' }
  }

  const hostname = url.hostname.toLowerCase().replace(/\.$/, '')
  if (!hostname) return { valid: false, message: 'The URL is missing a hostname.' }

  // IPv6 literals keep brackets in URL.hostname.
  if (hostname.includes(':')) {
    if (isBlockedIPv6(hostname)) {
      return { valid: false, message: 'Loopback, private and reserved addresses are not allowed.' }
    }
    return { valid: true }
  }

  if (BLOCKED_HOSTS.has(hostname) || BLOCKED_SUFFIXES.some((suffix) => hostname.endsWith(suffix))) {
    return { valid: false, message: 'Localhost and internal hostnames are not allowed.' }
  }

  const octets = parseIPv4(hostname)
  if (octets) {
    if (isBlockedIPv4(octets)) {
      return { valid: false, message: 'Private, loopback, link-local and metadata addresses are not allowed.' }
    }
    return { valid: true }
  }

  const labels = hostname.split('.')
  if (labels.length < 2) {
    return { valid: false, message: 'Enter a valid public domain name (e.g. example.com).' }
  }
  if (labels.every((label) => /^\d+$/.test(label))) {
    return { valid: false, message: 'Obfuscated IP addresses are not allowed.' }
  }
  if (labels.some((label) => !LABEL_RE.test(label))) {
    return { valid: false, message: 'The hostname contains invalid characters.' }
  }
  const tld = labels[labels.length - 1]
  if (tld.length < 2 || !/^([a-z]+|xn--[a-z0-9-]+)$/.test(tld)) {
    return { valid: false, message: 'Enter a valid public domain name (e.g. example.com).' }
  }

  return { valid: true }
}
