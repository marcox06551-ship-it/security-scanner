import { useState } from 'react'
import type { FormEvent } from 'react'
import { Globe, Loader2, Radar } from 'lucide-react'

interface ScanInputProps {
  onScan: (url: string) => void | Promise<void>
  scanning: boolean
  error?: string | null
  autoFocus?: boolean
}

const URL_PATTERN = /^(https?:\/\/)?([a-z0-9-]+\.)+[a-z]{2,}(\/\S*)?$/i

/** Client-side pre-check only; the server re-validates with SSRF protections. */
export function isValidUrlInput(value: string): boolean {
  const trimmed = value.trim()
  if (!trimmed || trimmed.length > 2048) return false
  return URL_PATTERN.test(trimmed)
}

export default function ScanInput({ onScan, scanning, error, autoFocus }: ScanInputProps) {
  const [url, setUrl] = useState('')
  const [localError, setLocalError] = useState<string | null>(null)

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (scanning) return
    if (!isValidUrlInput(url)) {
      setLocalError('Enter a valid website URL, e.g. https://example.com')
      return
    }
    setLocalError(null)
    void onScan(url.trim())
  }

  const displayedError = localError ?? error

  return (
    <form onSubmit={handleSubmit} className="w-full" noValidate>
      <div
        className={`flex flex-col gap-3 rounded-2xl border bg-surface-800/70 p-3 shadow-lg shadow-black/60 sm:flex-row sm:items-center ${
          displayedError ? 'border-red-500/50' : 'border-white/10 focus-within:border-brand-500/50'
        }`}
      >
        <div className="flex flex-1 items-center gap-3 px-2">
          <Globe className="h-5 w-5 shrink-0 text-zinc-400" aria-hidden />
          <input
            type="url"
            inputMode="url"
            autoComplete="url"
            autoFocus={autoFocus}
            value={url}
            onChange={(event) => {
              setUrl(event.target.value)
              if (localError) setLocalError(null)
            }}
            placeholder="https://example.com"
            aria-label="Website URL to scan"
            aria-invalid={Boolean(displayedError)}
            className="w-full bg-transparent py-2.5 text-base text-white outline-none placeholder:text-zinc-500"
          />
        </div>
        <button
          type="submit"
          disabled={scanning}
          className="font-display inline-flex items-center justify-center gap-2 rounded-xl bg-brand-500 px-6 py-3 text-sm font-semibold text-black transition-all hover:bg-brand-400 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {scanning ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
              Scanning…
            </>
          ) : (
            <>
              <Radar className="h-4 w-4" aria-hidden />
              Scan Website
            </>
          )}
        </button>
      </div>
      {displayedError ? (
        <p className="mt-2 px-1 text-sm text-red-300" role="alert">
          {displayedError}
        </p>
      ) : (
        <p className="mt-2 px-1 text-xs text-zinc-400">
          Only scan websites you own or have permission to test.
        </p>
      )}
    </form>
  )
}
