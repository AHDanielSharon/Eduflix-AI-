import React from 'react'
import { AlertCircle, KeyRound, Info } from 'lucide-react'

export default function ApiStatusBanner({ configStatus }) {
  if (!configStatus || configStatus.live_mode_available) return null

  return (
    <div className="mx-auto mb-8 max-w-4xl animate-fadeIn">
      <div className="glass-card flex flex-col gap-3 rounded-2xl border-amber-500/30 bg-amber-500/[0.06] p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 rounded-lg bg-amber-500/20 p-2 text-amber-300">
            <AlertCircle className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-semibold text-amber-200">
              Demonstration Mode — Missing API Keys ({configStatus.missing_keys.join(', ')})
            </p>
            <p className="mt-0.5 text-xs leading-relaxed text-amber-100/80">
              You can explore the complete workflow immediately with clearly labelled sample curriculum data.
              To unlock live Gemini AI research and real embeddable YouTube playback, add your keys to{' '}
              <code className="rounded bg-black/40 px-1.5 py-0.5 font-mono text-[11px] text-amber-200">
                backend/.env
              </code>{' '}
              and restart the backend.
            </p>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-1.5 rounded-full border border-amber-400/25 bg-black/30 px-3 py-1.5 text-[11px] font-medium text-amber-200">
          <KeyRound className="h-3.5 w-3.5" />
          No fake live results
        </div>
      </div>
    </div>
  )
}

export function DemoLessonBadge({ compact = false }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-500/15 font-semibold text-amber-200 ${
        compact ? 'px-2 py-0.5 text-[10px]' : 'px-3 py-1 text-xs'
      }`}
    >
      <Info className={compact ? 'h-3 w-3' : 'h-3.5 w-3.5'} />
      {compact ? 'Demo Sample' : 'Demonstration Mode — Sample Data'}
    </span>
  )
}
