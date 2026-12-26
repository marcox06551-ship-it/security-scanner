import { describe, expect, it } from 'vitest'
import { validateTargetUrlInput } from './targetValidation'

describe('validateTargetUrlInput', () => {
  it('accepts public http and https URLs', () => {
    expect(validateTargetUrlInput('https://example.com').valid).toBe(true)
    expect(validateTargetUrlInput('example.com').valid).toBe(true)
    expect(validateTargetUrlInput('http://sub.example.org/app?x=1').valid).toBe(true)
    expect(validateTargetUrlInput('https://93.184.216.34').valid).toBe(true)
  })

  it('rejects localhost, loopback and private ranges', () => {
    for (const url of [
      'http://localhost',
      'http://127.0.0.1',
      'http://0.0.0.0',
      'http://10.0.0.5',
      'http://172.16.4.2',
      'http://192.168.1.1',
      'http://169.254.169.254',
      'http://100.64.0.1',
      'http://[::1]',
      'http://intranet',
    ]) {
      expect(validateTargetUrlInput(url).valid, url).toBe(false)
    }
  })

  it('rejects unsupported schemes and embedded credentials', () => {
    for (const url of [
      'ftp://example.com',
      'file:///etc/passwd',
      'javascript:alert(1)',
      'https://user:pass@example.com',
      'https://example.com:22',
    ]) {
      expect(validateTargetUrlInput(url).valid, url).toBe(false)
    }
  })

  it('rejects internal suffixes, invalid hostnames and empty input', () => {
    for (const url of [
      'https://metadata.google.internal',
      'https://service.internal',
      'https://host.local',
      'https://-bad.example.com',
      'https://example',
      'https://2130706433',
      '',
      '   ',
    ]) {
      expect(validateTargetUrlInput(url).valid, url).toBe(false)
    }
  })
})
