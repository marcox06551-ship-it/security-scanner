import { useState } from 'react'
import type { FormEvent } from 'react'
import { Bot, CornerDownLeft, Loader2, Sparkles } from 'lucide-react'
import { askAssistant } from '../lib/api'
import type { AssistantAnswer } from '../types/api'

interface Message {
  role: 'user' | 'assistant'
  text: string
}

const SUGGESTED_QUESTIONS = [
  'What is Content Security Policy?',
  'Why does my score drop for missing headers?',
  'What does this scanner actually check?',
  'How are cookie flags judged?',
]

/** Minimal markdown: **bold**, `code`, fenced blocks, bullet lines. */
function renderMarkdownLite(text: string) {
  const blocks = text.split(/```(?:[a-z]*\n)?([\s\S]*?)```/g)
  return blocks.map((block, index) => {
    if (index % 2 === 1) {
      return (
        <pre
          key={index}
          className="my-2 overflow-x-auto rounded-lg border border-white/10 bg-black/50 p-3 font-mono text-xs text-brand-300"
        >
          {block.trim()}
        </pre>
      )
    }
    return block.split('\n').map((line, lineIndex) => {
      const bullet = line.trimStart().startsWith('* ') || line.trimStart().startsWith('- ')
      const content = bullet ? line.trimStart().slice(2) : line
      const parts = content.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).filter(Boolean)
      const rendered = parts.map((part, partIndex) => {
        if (part.startsWith('**') && part.endsWith('**')) {
          return (
            <strong key={partIndex} className="font-semibold text-white">
              {part.slice(2, -2)}
            </strong>
          )
        }
        if (part.startsWith('`') && part.endsWith('`')) {
          return (
            <code key={partIndex} className="rounded bg-white/10 px-1 py-0.5 font-mono text-[0.85em] text-brand-300">
              {part.slice(1, -1)}
            </code>
          )
        }
        return part
      })
      return bullet ? (
        <li key={lineIndex} className="ml-4 list-disc">
          {rendered}
        </li>
      ) : (
        <p key={lineIndex} className={line.trim() === '' ? 'h-2' : ''}>
          {rendered}
        </p>
      )
    })
  })
}

export default function AssistantPanel({ scanId }: { scanId?: number | null }) {
  const [messages, setMessages] = useState<Message[]>([])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [disclaimer, setDisclaimer] = useState<string | null>(null)

  const ask = async (text: string) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }])
    setQuestion('')
    setLoading(true)
    setError(null)
    try {
      const answer: AssistantAnswer = await askAssistant(trimmed, scanId ?? undefined)
      setDisclaimer(answer.disclaimer)
      setMessages((prev) => [...prev, { role: 'assistant', text: answer.answer }])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'The assistant is unavailable right now.')
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    void ask(question)
  }

  return (
    <section className="card p-5" aria-label="AI security assistant">
      <div className="mb-4 flex items-center gap-2.5">
        <span className="grid h-9 w-9 place-items-center rounded-lg bg-accent-500/15 ring-1 ring-accent-500/40">
          <Sparkles className="h-5 w-5 text-accent-400" aria-hidden />
        </span>
        <div>
          <h2 className="font-display font-semibold text-white">AI Security Assistant</h2>
          <p className="text-xs text-zinc-400">Explanations in plain language — educational only.</p>
        </div>
      </div>

      {messages.length === 0 && !loading && (
        <div className="mb-4 flex flex-wrap gap-2">
          {SUGGESTED_QUESTIONS.map((suggestion) => (
            <button
              key={suggestion}
              onClick={() => void ask(suggestion)}
              className="rounded-full border border-white/10 bg-white/5 px-3 py-1.5 text-xs text-zinc-300 transition-colors hover:border-brand-500/40 hover:text-white"
            >
              {suggestion}
            </button>
          ))}
        </div>
      )}

      <div className="max-h-96 space-y-4 overflow-y-auto pr-1" aria-live="polite">
        {messages.map((message, index) =>
          message.role === 'user' ? (
            <div key={index} className="flex justify-end">
              <p className="max-w-[85%] rounded-2xl rounded-br-sm bg-brand-500/15 px-4 py-2.5 text-sm text-brand-100 ring-1 ring-brand-500/30">
                {message.text}
              </p>
            </div>
          ) : (
            <div key={index} className="flex gap-3">
              <span className="mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-accent-500/15 ring-1 ring-accent-500/40">
                <Bot className="h-4 w-4 text-accent-400" aria-hidden />
              </span>
              <div className="max-w-[85%] space-y-1 text-sm leading-relaxed text-zinc-100 [&_li]:leading-snug">
                {renderMarkdownLite(message.text)}
              </div>
            </div>
          ),
        )}
        {loading && (
          <div className="flex items-center gap-2 text-sm text-zinc-400">
            <Loader2 className="h-4 w-4 animate-spin text-accent-400" aria-hidden />
            Thinking…
          </div>
        )}
        {error && (
          <p className="text-sm text-red-300" role="alert">
            {error}
          </p>
        )}
      </div>

      <form onSubmit={handleSubmit} className="mt-4 flex items-center gap-2 border-t border-white/5 pt-4">
        <input
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask about a header, cookie flag, or attack technique…"
          aria-label="Ask the security assistant"
          maxLength={1000}
          className="flex-1 rounded-xl border border-white/10 bg-black/30 px-4 py-2.5 text-sm text-white outline-none placeholder:text-zinc-500 focus:border-accent-500/50"
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="inline-flex items-center gap-1.5 rounded-xl bg-accent-500/90 px-4 py-2.5 text-sm font-semibold text-surface-950 transition-colors hover:bg-accent-400 disabled:opacity-50"
        >
          Ask
          <CornerDownLeft className="h-3.5 w-3.5" aria-hidden />
        </button>
      </form>

      {disclaimer && (
        <p className="mt-3 rounded-lg border border-white/5 bg-white/[0.03] p-3 text-[11px] leading-relaxed text-zinc-400">
          {disclaimer}
        </p>
      )}
    </section>
  )
}
