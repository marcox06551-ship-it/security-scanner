import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Info, Loader2, Plus } from 'lucide-react'
import { Button } from '../../components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card'
import { Input } from '../../components/ui/input'
import { Label } from '../../components/ui/label'
import { createTarget } from '../../services/targets'
import { validateTargetUrlInput } from '../../utils/targetValidation'

const REJECTED_PATTERNS = [
  'Localhost, loopback and private IP ranges',
  'Link-local addresses and cloud metadata endpoints',
  'Unsupported URL schemes (only http/https)',
  'Invalid or unresolvable hostnames',
  'URLs with embedded credentials',
  'Non-standard ports (only 80 and 443)',
]

export default function TargetForm() {
  const navigate = useNavigate()
  const [url, setUrl] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [scopeInput, setScopeInput] = useState('')
  const [urlError, setUrlError] = useState<string | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (submitting) return
    setSubmitError(null)

    const check = validateTargetUrlInput(url)
    if (!check.valid) {
      setUrlError(check.message ?? 'Enter a valid target URL.')
      return
    }
    setUrlError(null)

    const scopePaths = scopeInput
      .split(/[\n,]+/)
      .map((value) => value.trim())
      .filter(Boolean)

    setSubmitting(true)
    try {
      const target = await createTarget({
        url: url.trim(),
        name: name.trim() || null,
        description: description.trim() || null,
        scope_paths: scopePaths,
      })
      navigate('/targets', {
        state: { notice: `Target ${target.hostname} registered. No scan was started.` },
      })
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : 'Could not register the target.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle>Register a target</CardTitle>
          <CardDescription>
            Add a website you own or are explicitly authorized to test.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={(event) => void handleSubmit(event)} className="space-y-5" noValidate>
            <div>
              <Label htmlFor="target-url">Target URL</Label>
              <Input
                id="target-url"
                type="url"
                inputMode="url"
                autoComplete="url"
                placeholder="https://example.com"
                value={url}
                onChange={(event) => {
                  setUrl(event.target.value)
                  if (urlError) setUrlError(null)
                }}
                aria-invalid={Boolean(urlError)}
                aria-describedby={urlError ? 'target-url-error' : 'target-url-hint'}
                required
              />
              {urlError ? (
                <p id="target-url-error" role="alert" className="mt-1.5 text-xs text-brand-300">
                  {urlError}
                </p>
              ) : (
                <p id="target-url-hint" className="mt-1.5 text-xs text-zinc-500">
                  Must be a public http:// or https:// destination.
                </p>
              )}
            </div>

            <div>
              <Label htmlFor="target-name">
                Name <span className="font-normal text-zinc-500">(optional)</span>
              </Label>
              <Input
                id="target-name"
                maxLength={120}
                placeholder="Production website"
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </div>

            <div>
              <Label htmlFor="target-description">
                Description <span className="font-normal text-zinc-500">(optional)</span>
              </Label>
              <Input
                id="target-description"
                maxLength={500}
                placeholder="Owner, environment or authorization note"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
              />
            </div>

            <div>
              <Label htmlFor="target-scopes">
                Path scopes <span className="font-normal text-zinc-500">(optional)</span>
              </Label>
              <textarea
                id="target-scopes"
                rows={3}
                placeholder={'/app\n/docs'}
                value={scopeInput}
                onChange={(event) => setScopeInput(event.target.value)}
                className="w-full rounded-lg border border-white/10 bg-black/30 px-3.5 py-2.5 font-mono text-sm text-white outline-none placeholder:text-zinc-600 focus:border-brand-500/60"
              />
              <p className="mt-1.5 text-xs text-zinc-500">
                One path prefix per line or comma-separated. The hostname itself is always added as a
                domain scope.
              </p>
            </div>

            {submitError && (
              <p
                role="alert"
                className="rounded-lg border border-brand-500/30 bg-brand-500/10 px-3.5 py-2.5 text-sm text-brand-200"
              >
                {submitError}
              </p>
            )}

            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" disabled={submitting}>
                {submitting ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
                ) : (
                  <Plus className="h-4 w-4" aria-hidden />
                )}
                {submitting ? 'Registering…' : 'Register target'}
              </Button>
              <Button type="button" variant="ghost" onClick={() => navigate('/targets')}>
                Cancel
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <div className="space-y-4">
        <Card className="border-brand-500/20 bg-brand-500/[0.04]">
          <CardContent className="p-5">
            <h2 className="font-display flex items-center gap-2 text-sm font-semibold text-white">
              <Info className="h-4 w-4 text-brand-400" aria-hidden />
              Registration is not scanning
            </h2>
            <p className="mt-2 text-xs leading-relaxed text-[#A1A1AA]">
              Registering a target only validates and stores the URL. It does not contact the
              website or start a scan.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Rejected destinations</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2 text-xs text-[#A1A1AA]">
              {REJECTED_PATTERNS.map((pattern) => (
                <li key={pattern} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-brand-500" aria-hidden />
                  {pattern}
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
