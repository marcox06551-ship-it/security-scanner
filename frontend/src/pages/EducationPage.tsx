import { GraduationCap } from 'lucide-react'
import AssistantPanel from '../components/AssistantPanel'
import CollapsibleCard from '../components/CollapsibleCard'
import ProtectedRoute from '../components/ProtectedRoute'

interface Topic {
  title: string
  summary: string
  points: string[]
}

const TOPICS: Topic[] = [
  {
    title: 'Content-Security-Policy (CSP)',
    summary: 'An allow-list of where scripts, styles and other content may come from — the strongest defence against XSS.',
    points: [
      "Start with: Content-Security-Policy: default-src 'self'",
      'Add specific sources only when you truly need them (CDNs, analytics).',
      "Avoid 'unsafe-inline' and 'unsafe-eval' — they disable most of CSP's protection.",
      'Roll out with the Report-Only header first and watch console violations.',
    ],
  },
  {
    title: 'Strict-Transport-Security (HSTS)',
    summary: "Tells browsers to only ever reach your site over HTTPS, even before the first request.",
    points: [
      'Recommended: max-age=31536000; includeSubDomains',
      'Submit high-assurance domains to the HSTS preload list.',
      'Enable includeSubDomains only after every subdomain serves valid HTTPS.',
    ],
  },
  {
    title: 'X-Frame-Options & frame-ancestors',
    summary: 'Stops other sites embedding your pages in iframes — the clickjacking defence.',
    points: [
      'Modern: CSP frame-ancestors directive.',
      'Legacy (still honoured): X-Frame-Options: DENY or SAMEORIGIN.',
      'Send both for maximum browser coverage.',
    ],
  },
  {
    title: 'Cookie flags: Secure, HttpOnly, SameSite',
    summary: 'Three attributes that decide when and how cookies travel.',
    points: [
      'Secure: cookie only sent over HTTPS.',
      'HttpOnly: JavaScript cannot read it — blunts XSS impact.',
      'SameSite=Lax/Strict: mitigates CSRF by limiting cross-site sending.',
    ],
  },
  {
    title: 'TLS certificates',
    summary: 'The cryptographic identity and encryption layer of HTTPS.',
    points: [
      "Automate issuance/renewal (e.g. Let's Encrypt + ACME).",
      'Monitor expiry — a lapsed cert takes your site offline for visitors.',
      'TLS 1.2 minimum, TLS 1.3 preferred; disable legacy protocols.',
    ],
  },
  {
    title: 'What a passive scan can and cannot tell you',
    summary: 'Scan results are a hygiene snapshot, not a security guarantee.',
    points: [
      'Sees: headers, cookies, certificate, redirects — what any visitor sees.',
      'Cannot see: vulnerable dependencies, logic bugs, weak passwords, patched-but-unreleased flaws.',
      'Never assume a high score means "secure"; treat it as a configuration baseline.',
    ],
  },
]

function EducationContent() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <header className="mb-8">
        <h1 className="font-display flex items-center gap-3 text-2xl font-bold text-white sm:text-3xl">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-500/15 ring-1 ring-brand-500/40">
            <GraduationCap className="h-5 w-5 text-brand-400" aria-hidden />
          </span>
          Security Education
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-zinc-200">
          Plain-language explanations of everything SecureScan checks — what each control does, why it matters,
          and how to implement it.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          {TOPICS.map((topic) => (
            <CollapsibleCard key={topic.title} title={topic.title} summary={topic.summary}>
              <ul className="space-y-2">
                {topic.points.map((point) => (
                  <li key={point} className="flex gap-2.5 text-sm leading-relaxed text-zinc-300">
                    <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-400" aria-hidden />
                    {point}
                  </li>
                ))}
              </ul>
            </CollapsibleCard>
          ))}
        </div>
        <div className="lg:col-span-1">
          <AssistantPanel />
        </div>
      </div>
    </div>
  )
}

export default function EducationPage() {
  return (
    <ProtectedRoute>
      <EducationContent />
    </ProtectedRoute>
  )
}
