import React, { useEffect, useState } from 'react'
import {
  HelpCircle,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Loader2,
  ChevronDown,
  ChevronUp,
  Trophy,
  PlayCircle,
  AlertTriangle,
} from 'lucide-react'
import { api } from '../api/client'

function diffChip(diff) {
  switch ((diff || '').toLowerCase()) {
    case 'easy':
      return 'border-emerald-400/30 bg-emerald-500/15 text-emerald-200'
    case 'hard':
      return 'border-rose-400/30 bg-rose-500/15 text-rose-200'
    default:
      return 'border-amber-400/30 bg-amber-500/15 text-amber-200'
  }
}

export default function QuizPanel({ lessonId, lessonContext = null, segments = [], onWatchChapter }) {
  const [quiz, setQuiz] = useState(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [answers, setAnswers] = useState({})
  const [submitted, setSubmitted] = useState(false)
  const [openShorts, setOpenShorts] = useState({})

  useEffect(() => {
    let active = true
    setLoading(true)
    api
      .getQuiz(lessonId)
      .then((data) => {
        if (active) setQuiz(data)
      })
      .catch(() => {
        if (active) setQuiz(null)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [lessonId])

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      const data = await api.generateQuiz(lessonId, lessonContext)
      setQuiz(data)
      setAnswers({})
      setSubmitted(false)
    } finally {
      setGenerating(false)
    }
  }

  const findMatchingChapterIndex = (chapterTitle) => {
    if (!chapterTitle || !segments.length) return 0
    const low = chapterTitle.toLowerCase()
    const exact = segments.findIndex(
      (s) =>
        (s.chapter_title || '').toLowerCase() === low ||
        (s.subtopic_title || '').toLowerCase() === low
    )
    if (exact >= 0) return exact
    const partial = segments.findIndex(
      (s) =>
        (s.chapter_title || '').toLowerCase().includes(low) ||
        low.includes((s.chapter_title || '').toLowerCase()) ||
        low.includes((s.subtopic_title || '').toLowerCase())
    )
    return partial >= 0 ? partial : 0
  }

  if (loading) {
    return (
      <div className="glass-card flex items-center justify-center rounded-3xl p-12 text-slate-300">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-emerald-400" />
        Loading practice quiz...
      </div>
    )
  }

  if (!quiz) {
    return (
      <div className="glass-card rounded-3xl p-10 text-center">
        <div className="mx-auto mb-3 inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/15 text-emerald-300">
          <HelpCircle className="h-7 w-7" />
        </div>
        <h3 className="text-xl font-bold text-white">Practice Quiz & MCQs</h3>
        <p className="mx-auto mt-2 max-w-lg text-sm text-slate-300">
          Test your understanding with realistic exam-level MCQs and short-answer questions. Wrong answers jump you straight back to the exact video chapter to rewatch.
        </p>
        <button
          onClick={handleGenerate}
          disabled={generating}
          className="neon-btn mt-6 inline-flex items-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold text-white"
        >
          {generating ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Building Practice Quiz...
            </>
          ) : (
            <>
              <HelpCircle className="h-4 w-4" />
              Generate Exam Quiz
            </>
          )}
        </button>
      </div>
    )
  }

  const mcqs = quiz.mcqs || []
  const shortAnswers = quiz.short_answers || []
  const score = mcqs.reduce(
    (acc, q) => acc + (answers[q.id] === q.correct_index ? 1 : 0),
    0
  )
  const weakChapters = submitted
    ? Array.from(
        new Set(
          mcqs
            .filter((q) => answers[q.id] !== q.correct_index && q.chapter)
            .map((q) => q.chapter)
        )
      )
    : []

  return (
    <div className="space-y-6">
      <div className="glass-card flex flex-wrap items-center justify-between gap-3 rounded-2xl p-4">
        <div>
          <h3 className="text-lg font-bold text-white">
            Exam Practice Quiz ({mcqs.length} MCQs • {shortAnswers.length} Written Qs)
          </h3>
          {quiz.is_demo && (
            <p className="text-xs text-amber-300">
              Sample Demonstration Mode quiz — add GEMINI_API_KEY for live quiz generation.
            </p>
          )}
        </div>
        <button
          onClick={handleGenerate}
          disabled={generating}
          className="flex items-center gap-1.5 rounded-xl border border-white/15 bg-black/30 px-3.5 py-2 text-xs font-medium text-slate-200 transition hover:bg-white/10"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${generating ? 'animate-spin' : ''}`} />
          Regenerate Quiz
        </button>
      </div>

      {submitted && (
        <div className="glass-card flex items-center justify-between rounded-2xl border-emerald-400/40 bg-emerald-950/45 p-5">
          <div className="flex items-center gap-3">
            <Trophy className="h-7 w-7 text-emerald-300" />
            <div>
              <p className="text-base font-bold text-white">
                Score: {score} / {mcqs.length} ({mcqs.length ? Math.round((score / mcqs.length) * 100) : 0}%)
              </p>
              <p className="text-xs text-emerald-200/85">
                Review each explanation below or jump straight to missed chapters.
              </p>
            </div>
          </div>
          <button
            onClick={() => {
              setAnswers({})
              setSubmitted(false)
            }}
            className="rounded-xl border border-white/20 bg-black/35 px-4 py-2 text-xs font-semibold text-white hover:bg-black/55"
          >
            Retake Test
          </button>
        </div>
      )}

      {submitted && weakChapters.length > 0 && onWatchChapter && (
        <div className="glass-card rounded-2xl border-amber-400/35 bg-amber-950/35 p-4">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-200">
            <AlertTriangle className="h-4 w-4 text-amber-300" />
            Weak Concepts to Rewatch
          </div>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {weakChapters.map((ch) => (
              <button
                key={ch}
                type="button"
                onClick={() => onWatchChapter(findMatchingChapterIndex(ch))}
                className="inline-flex items-center gap-1.5 rounded-xl border border-amber-400/30 bg-black/35 px-3 py-1.5 text-xs font-medium text-amber-100 transition hover:bg-amber-500/20"
              >
                <PlayCircle className="h-3.5 w-3.5 text-amber-300" />
                Rewatch: {ch}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* MCQs */}
      <div className="space-y-4">
        {mcqs.map((q, idx) => {
          const picked = answers[q.id]
          const isCorrect = submitted && picked === q.correct_index
          const isWrong = submitted && picked !== undefined && picked !== q.correct_index

          return (
            <div key={q.id || idx} className="glass-card rounded-2xl p-5">
              <div className="mb-2 flex flex-wrap items-center gap-2">
                {q.difficulty && (
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-[10px] font-bold uppercase ${diffChip(
                      q.difficulty
                    )}`}
                  >
                    {q.difficulty}
                  </span>
                )}
                {q.chapter && (
                  <span className="text-[11px] text-slate-400">{q.chapter}</span>
                )}
              </div>

              <div className="flex items-start justify-between gap-2">
                <p className="text-sm font-semibold leading-relaxed text-white">
                  <span className="mr-2 text-emerald-300">Q{idx + 1}.</span>
                  {q.question}
                </p>
                {submitted &&
                  (isCorrect ? (
                    <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-400" />
                  ) : (
                    <XCircle className="h-5 w-5 shrink-0 text-rose-400" />
                  ))}
              </div>

              <div className="mt-3.5 grid gap-2">
                {(q.options || []).map((opt, optIdx) => {
                  const selected = picked === optIdx
                  let style =
                    'border-white/10 bg-black/25 text-slate-200 hover:border-emerald-400/50'
                  if (selected && !submitted) {
                    style = 'border-emerald-400 bg-emerald-600/25 text-white'
                  }
                  if (submitted) {
                    if (optIdx === q.correct_index) {
                      style = 'border-emerald-400/70 bg-emerald-500/20 text-emerald-100'
                    } else if (selected && isWrong) {
                      style = 'border-rose-400/70 bg-rose-500/20 text-rose-100'
                    } else {
                      style = 'border-white/5 bg-black/20 text-slate-500'
                    }
                  }

                  return (
                    <button
                      key={optIdx}
                      disabled={submitted}
                      onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                      className={`rounded-xl border px-4 py-2.5 text-left text-xs font-medium leading-relaxed transition ${style}`}
                    >
                      <span className="mr-2 font-bold opacity-80">
                        {String.fromCharCode(65 + optIdx)}.
                      </span>
                      {opt}
                    </button>
                  )
                })}
              </div>

              {submitted && (q.explanation || (isWrong && onWatchChapter)) && (
                <div className="mt-3 flex flex-col gap-2 rounded-xl border border-white/10 bg-black/35 px-4 py-2.5 text-xs leading-relaxed text-slate-200 sm:flex-row sm:items-center sm:justify-between">
                  <p>
                    {q.explanation ? (
                      <>
                        <strong className="text-emerald-300">Explanation:</strong>{' '}
                        {String(q.explanation).replace(/\$\$/g, '').replace(/\$([^$\n]+)\$/g, '$1')}
                      </>
                    ) : (
                      <span className="text-amber-200">
                        Review the video chapter covering this question.
                      </span>
                    )}
                  </p>
                  {isWrong && onWatchChapter && (
                    <button
                      type="button"
                      onClick={() => onWatchChapter(findMatchingChapterIndex(q.chapter || q.question))}
                      className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-amber-400/50 bg-amber-500/20 px-3 py-1.5 text-[11px] font-bold text-amber-100 transition hover:bg-amber-500/35"
                    >
                      <PlayCircle className="h-3.5 w-3.5" />
                      Watch Video {findMatchingChapterIndex(q.chapter || q.question) + 1}
                    </button>
                  )}
                </div>
              )}
            </div>
          )
        })}
      </div>

      {!submitted && mcqs.length > 0 && (
        <div className="flex justify-end">
          <button
            onClick={() => setSubmitted(true)}
            className="neon-btn rounded-xl px-7 py-3 text-sm font-bold text-white"
          >
            Submit & Check Score
          </button>
        </div>
      )}

      {/* Short Answer Questions */}
      {shortAnswers.length > 0 && (
        <div className="space-y-3 pt-2">
          <h4 className="text-lg font-bold text-white">Short-Answer & Descriptive Questions</h4>
          {shortAnswers.map((sa, idx) => {
            const isOpen = !!openShorts[sa.id || idx]
            return (
              <div key={sa.id || idx} className="glass-card rounded-2xl p-5">
                <button
                  onClick={() =>
                    setOpenShorts((prev) => ({ ...prev, [sa.id || idx]: !isOpen }))
                  }
                  className="flex w-full items-center justify-between gap-3 text-left"
                >
                  <div>
                    <div className="mb-1 flex items-center gap-2">
                      {sa.marks && (
                        <span className="rounded-full border border-teal-400/35 bg-teal-500/15 px-2.5 py-0.5 text-[10px] font-bold text-teal-200">
                          {sa.marks} Marks
                        </span>
                      )}
                      {sa.chapter && (
                        <span className="text-[11px] text-slate-400">{sa.chapter}</span>
                      )}
                    </div>
                    <p className="text-sm font-semibold text-white">
                      <span className="mr-2 text-emerald-300">S{idx + 1}.</span>
                      {sa.question}
                    </p>
                  </div>
                  {isOpen ? (
                    <ChevronUp className="h-4 w-4 shrink-0 text-slate-300" />
                  ) : (
                    <ChevronDown className="h-4 w-4 shrink-0 text-slate-300" />
                  )}
                </button>
                {isOpen && (
                  <div className="mt-3.5 space-y-2.5 rounded-xl border border-emerald-400/25 bg-emerald-950/35 px-4 py-3.5 text-xs leading-relaxed text-slate-100">
                    <p>
                      <strong className="text-emerald-300">Model Answer:</strong>{' '}
                      {sa.sample_answer}
                    </p>
                    {sa.marking_points && sa.marking_points.length > 0 && (
                      <div className="border-t border-white/10 pt-2.5">
                        <p className="mb-1.5 font-bold text-teal-200">Marking Scheme:</p>
                        <ul className="space-y-1">
                          {sa.marking_points.map((mp, mIdx) => (
                            <li key={mIdx} className="flex items-start gap-2">
                              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-teal-300" />
                              <span>{mp}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
