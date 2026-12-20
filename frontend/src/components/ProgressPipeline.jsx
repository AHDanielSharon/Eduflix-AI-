import React from 'react'
import { getLanguageLabel } from '../utils/format'
import {
  Brain,
  Search,
  FileText,
  ShieldCheck,
  Scissors,
  ListOrdered,
  PlayCircle,
  CheckCircle2,
  Loader2,
  XCircle,
} from 'lucide-react'

const STAGES = [
  { key: 'understanding_topic', label: 'Understanding topic', icon: Brain },
  { key: 'searching_sources', label: 'Searching educational sources', icon: Search },
  { key: 'analysing_content', label: 'Analysing video content', icon: FileText },
  { key: 'checking_relevance', label: 'Checking relevance', icon: ShieldCheck },
  { key: 'selecting_segments', label: 'Selecting useful segments', icon: Scissors },
  { key: 'arranging_lesson', label: 'Arranging lesson', icon: ListOrdered },
  { key: 'preparing_player', label: 'Preparing player', icon: PlayCircle },
]

export default function ProgressPipeline({ job }) {
  if (!job) return null

  const activeIdx = STAGES.findIndex((s) => s.key === job.stage)
  const isCompleted = job.status === 'completed'
  const isFailed = job.status === 'failed'

  return (
    <div className="mx-auto max-w-3xl animate-fadeIn space-y-6">
      <div className="glass-card rounded-3xl p-6 sm:p-8">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-sky-400">
              Live Backend Pipeline
            </p>
            <h2 className="mt-1 text-2xl font-bold text-white">{job.topic}</h2>
            <p className="mt-1 text-sm text-slate-400">
              Status:{' '}
              <span className="font-medium text-slate-200">{job.stage_label}</span>
              <span className="ml-2 rounded-full border border-sky-400/30 bg-sky-500/10 px-2 py-0.5 text-[10px] font-semibold text-sky-300">
                Videos: {getLanguageLabel(job.language)}
              </span>
              {job.mode === 'demo' && (
                <span className="ml-2 rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
                  Demo Sample Mode
                </span>
              )}
            </p>
          </div>
          <div className="text-right">
            <span className="text-3xl font-extrabold gradient-text">
              {job.progress_pct}%
            </span>
          </div>
        </div>

        {/* Real progress bar */}
        <div className="mt-5 h-2.5 w-full overflow-hidden rounded-full bg-slate-800/80">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              isFailed
                ? 'bg-rose-500'
                : isCompleted
                ? 'bg-emerald-400'
                : 'bg-gradient-to-r from-sky-400 via-indigo-500 to-purple-500'
            }`}
            style={{ width: `${Math.max(3, job.progress_pct || 0)}%` }}
          />
        </div>

        {isFailed && job.error_message && (
          <div className="mt-5 flex items-start gap-3 overflow-hidden rounded-2xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-200">
            <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
            <div className="min-w-0 flex-1">
              <p className="font-semibold">Pipeline stopped</p>
              <p className="mt-1 break-words text-xs leading-relaxed text-rose-100/85">
                {job.error_message}
              </p>
            </div>
          </div>
        )}

        {/* Stage Checklist */}
        <div className="mt-6 grid gap-2.5 sm:grid-cols-1">
          {STAGES.map((stage, idx) => {
            const Icon = stage.icon
            const done = isCompleted || (activeIdx > idx && activeIdx !== -1)
            const current = !isCompleted && !isFailed && activeIdx === idx

            return (
              <div
                key={stage.key}
                className={`flex items-center justify-between rounded-2xl border px-4 py-3 transition ${
                  current
                    ? 'border-sky-400/50 bg-sky-500/10 shadow-lg shadow-sky-500/10'
                    : done
                    ? 'border-emerald-500/25 bg-emerald-500/[0.06]'
                    : 'border-white/5 bg-white/[0.02] opacity-60'
                }`}
              >
                <div className="flex items-center gap-3">
                  <div
                    className={`flex h-9 w-9 items-center justify-center rounded-xl ${
                      done
                        ? 'bg-emerald-500/20 text-emerald-300'
                        : current
                        ? 'bg-sky-500/20 text-sky-300'
                        : 'bg-slate-800 text-slate-500'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <span
                    className={`text-sm font-medium ${
                      done
                        ? 'text-emerald-200'
                        : current
                        ? 'text-white'
                        : 'text-slate-400'
                    }`}
                  >
                    {stage.label}
                  </span>
                </div>
                <div>
                  {done ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                  ) : current ? (
                    <Loader2 className="h-4 w-4 animate-spin text-sky-400" />
                  ) : (
                    <span className="h-2 w-2 rounded-full bg-slate-700 inline-block" />
                  )}
                </div>
              </div>
            )
          })}
        </div>

        {/* Real backend logs */}
        {job.logs && job.logs.length > 0 && (
          <div className="mt-6 rounded-2xl border border-white/10 bg-black/40 p-4">
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Backend Task Log
            </p>
            <div className="max-h-40 space-y-1.5 overflow-y-auto font-mono text-xs text-slate-300">
              {job.logs.map((entry, idx) => (
                <div key={idx} className="flex gap-2">
                  <span className="shrink-0 text-sky-400/80">[{entry.stage}]</span>
                  <span>{entry.message}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
