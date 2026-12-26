import { describe, expect, it } from 'vitest'
import { formatMs, relativeDate, titleCaseHeader } from './format'

describe('format helpers', () => {
  it('formats milliseconds and seconds', () => {
    expect(formatMs(null)).toBe('—')
    expect(formatMs(450)).toBe('450 ms')
    expect(formatMs(1500)).toBe('1.50 s')
  })

  it('title-cases header names', () => {
    expect(titleCaseHeader('content-security-policy')).toBe('Content-Security-Policy')
  })

  it('formats relative dates', () => {
    const now = Date.now()
    expect(relativeDate(new Date(now - 10_000).toISOString())).toBe('Just now')
    expect(relativeDate(new Date(now - 5 * 60_000).toISOString())).toBe('5m ago')
    expect(relativeDate('not-a-date')).toBe('not-a-date')
  })

  it('treats naive API timestamps as UTC', () => {
    const naiveUtc = new Date(Date.now() - 20_000).toISOString().slice(0, 19)
    expect(relativeDate(naiveUtc)).toBe('Just now')
  })
})
