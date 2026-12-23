import { useEffect, useState } from 'react'
import { scoreColor, scoreRingColor } from '../lib/format'

interface ScoreRingProps {
  score: number
  size?: number
  label?: string
}

export default function ScoreRing({ score, size = 160, label }: ScoreRingProps) {
  const [displayed, setDisplayed] = useState(0)
  const stroke = size >= 140 ? 10 : 7
  const radius = (size - stroke) / 2
  const circumference = 2 * Math.PI * radius
  const target = Math.max(0, Math.min(100, score))

  useEffect(() => {
    const duration = 900
    const start = performance.now()
    let frame: number
    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration)
      const eased = 1 - Math.pow(1 - progress, 3)
      setDisplayed(Math.round(eased * target))
      if (progress < 1) frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [target])

  return (
    <div className="relative inline-grid place-items-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="rgba(255,255,255,0.07)" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={scoreRingColor(target)}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - displayed / 100)}
        />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">
        <div>
          <div className={`font-display font-bold ${scoreColor(target)} ${size >= 140 ? 'text-4xl' : 'text-2xl'}`} aria-hidden>
            {displayed}
          </div>
          {label && <div className="mt-0.5 text-[11px] uppercase tracking-widest text-zinc-400">{label}</div>}
        </div>
      </div>
      <span className="sr-only">{`Security score ${score} out of 100`}</span>
    </div>
  )
}
