import React, { useState } from 'react'
import {
  X,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ExternalLink,
  ShieldAlert,
} from 'lucide-react'
import { formatTime } from '../utils/format'

const STATUS_TABS = [
  { key: 'all', label: 'All Sources' },
  { key: 'selected', label: 'Selected' },
  { key: 'needs_review', label: 'Needs Review' },
  { key: 'rejected', label: 'Rejected' },
]

export default function SourceReviewModal({ candidates = [], onClose }) {
  const [filter, setFilter] = useState('all')

  const filtered =
    filter === 'all' ? candidates : candidates.filter((c) => c.status === filter)

  const badge = (status) => {
    if (status === 'selected') {
      return (
        <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/30 bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-300">
          <CheckCircle2 className="h-3 w-3" /> Selected
        </span>
      )
    }
    if (status === 'needs_review') {
      return (
        <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-amber-300">
          <AlertTriangle className="h-3 w-3" /> Needs Review
        </span>
      )
    }
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-rose-500/30 bg-rose-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-rose-300">
        <XCircle className="h-3 w-3" /> Rejected
      </span>
    )
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="glass-card flex max-h-[88vh] w-full max-w-4xl flex-col overflow-hidden rounded-3xl border border-white/15 bg-navy/95">
        <div className="flex items-center justify-between border-b border-white/10 px-6 py-4">
          <div>
            <h3 className="text-lg font-bold text-white">
              Source Selection & Scoring Audit
            </h3>
            <p className="text-xs text-slate-400">
              Weights: Semantic 35% • Coverage 25% • Quality 20% • Credibility 10% • Uniqueness 10%
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-300 hover:bg-white/10"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2 border-b border-white/10 px-6 py-3">
          {STATUS_TABS.map((t) => {
            const count =
              t.key === 'all'
                ? candidates.length
                : candidates.filter((c) => c.status === t.key).length
            return (
              <button
                key={t.key}
                onClick={() => setFilter(t.key)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                  filter === t.key
                    ? 'bg-sky-500/20 text-sky-200 border border-sky-400/40'
                    : 'bg-white/5 text-slate-400 border border-white/10 hover:text-white'
                }`}
              >
                {t.label} ({count})
              </button>
            )
          })}
        </div>

        <div className="flex items-center gap-2 bg-amber-500/[0.06] px-6 py-2.5 text-[11px] text-amber-200/90 border-b border-amber-500/20">
          <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
          <span>
            AI relevance scores evaluate alignment with available metadata/transcripts only. They do not certify factual accuracy.
          </span>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto p-6">
          {filtered.length === 0 ? (
            <p className="py-10 text-center text-sm text-slate-400">
              No sources in this category.
            </p>
          ) : (
            filtered.map((c, i) => {
              const bd = c.score_breakdown || {}
              return (
                <div
                  key={`${c.video_id}-${i}`}
                  className="rounded-2xl border border-white/10 bg-white/[0.03] p-4"
                >
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        {badge(c.status)}
                        <span className="text-[11px] text-slate-400">
                          {c.subtopic_title}
                        </span>
                      </div>
                      <h4 className="mt-1.5 text-sm font-semibold text-white">
                        {c.title}
                      </h4>
                      <p className="text-xs text-slate-400">
                        {c.channel_name} • {formatTime(c.duration_seconds)} •{' '}
                        {c.has_transcript ? 'Transcript available' : 'No transcript'}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-3">
                      <div className="text-right">
                        <div className="text-lg font-extrabold gradient-text">
                          {Number(c.score_total || 0).toFixed(1)}
                        </div>
                        <div className="text-[10px] uppercase text-slate-500">
                          / 100
                        </div>
                      </div>
                      <a
                        href={c.url}
                        target="_blank"
                        rel="noreferrer"
                        className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-300 hover:border-sky-400/40 hover:text-sky-300"
                        title="Open original source"
                      >
                        <ExternalLink className="h-4 w-4" />
                      </a>
                    </div>
                  </div>

                  {/* Score Breakdown Bars */}
                  <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-5">
                    {[
                      ['Semantic (35%)', bd.semantic_relevance],
                      ['Coverage (25%)', bd.educational_coverage],
                      ['Quality (20%)', bd.explanation_quality],
                      ['Credibility (10%)', bd.source_credibility],
                      ['Unique (10%)', bd.content_uniqueness],
                    ].map(([label, val]) => (
                      <div
                        key={label}
                        className="rounded-lg bg-black/30 px-2.5 py-1.5"
                      >
                        <div className="flex justify-between text-[10px] text-slate-400">
                          <span>{label.split(' ')[0]}</span>
                          <span className="font-semibold text-slate-200">
                            {val ?? 0}
                          </span>
                        </div>
                        <div className="mt-1 h-1 w-full rounded-full bg-slate-800">
                          <div
                            className="h-1 rounded-full bg-gradient-to-r from-sky-400 to-purple-500"
                            style={{ width: `${Math.min(100, Math.max(0, Number(val || 0)))}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>

                  {(c.evaluation_notes || c.rejection_reason) && (
                    <p className="mt-2.5 text-xs text-slate-300/90">
                      {c.rejection_reason ? (
                        <span className="text-rose-300 font-medium">
                          Reason: {c.rejection_reason}{' '}
                        </span>
                      ) : null}
                      {c.evaluation_notes}
                    </p>
                  )}
                </div>
              )
            })
          )}
        </div>
      </div>
    </div>
  )
}
