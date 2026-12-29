import React, { useRef, useState } from 'react'
import {
  ArrowRight,
  Clock,
  Layers,
  Trash2,
  Play,
  Globe,
  Upload,
  FileText,
  X,
  Search,
} from 'lucide-react'
import ApiStatusBanner, { DemoLessonBadge } from '../components/ApiStatusBanner'
import { formatDurationLabel, VIDEO_LANGUAGES, getLanguageLabel } from '../utils/format'

const EXAMPLE_TOPICS = [
  'Photosynthesis',
  'Neural Networks',
  'Thermodynamics',
  'DNA Replication',
  'Computer Networks DNS',
]

export default function HomePage({
  configStatus,
  recentLessons = [],
  onGenerate,
  onGenerateFromNotes,
  onOpenLesson,
  onDeleteLesson,
}) {
  const [inputMode, setInputMode] = useState('topic')
  const [topic, setTopic] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [videoLanguage, setVideoLanguage] = useState('en')
  const [submitting, setSubmitting] = useState(false)
  const fileInputRef = useRef(null)

  const handleSubmit = async (e, chosenTopic = null) => {
    if (e) e.preventDefault()
    if (submitting) return

    if (inputMode === 'notes' && !chosenTopic) {
      if (!selectedFile) return
      setSubmitting(true)
      try {
        await onGenerateFromNotes(selectedFile, videoLanguage)
      } finally {
        setSubmitting(false)
      }
      return
    }

    const finalTopic = (chosenTopic ?? topic).trim()
    if (!finalTopic) return
    setSubmitting(true)
    try {
      await onGenerate(finalTopic, videoLanguage)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="mx-auto max-w-[1440px] px-4 pb-20 pt-14 sm:px-6 lg:px-10">
      <ApiStatusBanner configStatus={configStatus} />

      {/* Clean Launch Hero */}
      <section className="mx-auto max-w-3xl text-center">
        <h1 className="text-4xl font-extrabold tracking-tight text-white drop-shadow-sm sm:text-6xl">
          What do you want to{' '}
          <span className="gradient-text">master today?</span>
        </h1>

        <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-slate-200/90 sm:text-base">
          Structured video lessons, AI tutoring, and practice MCQs from any topic or your uploaded notes.
        </p>

        {/* Language Selector */}
        <div className="mt-8 flex flex-wrap items-center justify-center gap-2">
          <span className="mr-1 inline-flex items-center gap-1.5 text-xs font-medium text-slate-200">
            <Globe className="h-3.5 w-3.5 text-emerald-300" />
            Language
          </span>
          {VIDEO_LANGUAGES.map((lang) => {
            const active = videoLanguage === lang.code
            return (
              <button
                key={lang.code}
                type="button"
                onClick={() => setVideoLanguage(lang.code)}
                className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold transition ${
                  active
                    ? 'border-emerald-400 bg-emerald-500/25 text-white shadow-md'
                    : 'border-white/15 bg-black/30 text-slate-200 hover:border-white/35 hover:text-white'
                }`}
              >
                {lang.label}
              </button>
            )
          })}
        </div>

        {/* Mode Switcher */}
        <div className="mt-6 inline-flex rounded-xl border border-white/15 bg-black/35 p-1">
          <button
            type="button"
            onClick={() => setInputMode('topic')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-xs font-semibold transition ${
              inputMode === 'topic' ? 'neon-btn text-white' : 'text-slate-300 hover:text-white'
            }`}
          >
            <Search className="h-3.5 w-3.5" />
            Topic
          </button>
          <button
            type="button"
            onClick={() => setInputMode('notes')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-xs font-semibold transition ${
              inputMode === 'notes' ? 'neon-btn text-white' : 'text-slate-300 hover:text-white'
            }`}
          >
            <Upload className="h-3.5 w-3.5" />
            Upload Notes
          </button>
        </div>

        {/* Input Form */}
        <form onSubmit={handleSubmit} className="mt-4">
          {inputMode === 'topic' ? (
            <div className="glass-card mx-auto flex max-w-2xl flex-col gap-2.5 rounded-2xl p-2 sm:flex-row sm:items-center">
              <input
                type="text"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="Enter a topic..."
                className="flex-1 bg-transparent px-4 py-3 text-base text-white placeholder-slate-400 focus:outline-none"
              />
              <button
                type="submit"
                disabled={!topic.trim() || submitting}
                className="neon-btn inline-flex items-center justify-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold text-white disabled:opacity-40"
              >
                Start Learning
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div className="glass-card mx-auto flex max-w-2xl flex-col gap-3 rounded-2xl border border-dashed border-emerald-400/40 p-5">
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".pdf,.pptx,.docx,.txt,.md,.jpg,.jpeg,.png,.webp"
                className="hidden"
                onChange={(e) => {
                  const files = Array.from(e.target.files || [])
                  if (files.length) setSelectedFile(files)
                }}
              />
              {!selectedFile ? (
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="flex flex-col items-center justify-center gap-2 rounded-xl border border-white/10 bg-black/20 px-4 py-7 transition hover:border-emerald-400/50 hover:bg-emerald-500/10"
                >
                  <Upload className="h-6 w-6 text-emerald-300" />
                  <p className="text-sm font-semibold text-white">
                    Upload printed or handwritten notes<br />
                    <span className="text-xs font-normal text-slate-300">One PDF, DOCX, PPTX, TXT or MD file, or multiple JPG, PNG or WebP photos</span>
                  </p>
                </button>
              ) : (
                <div className="flex items-center justify-between gap-3 rounded-xl border border-emerald-400/35 bg-emerald-500/10 px-4 py-3">
                  <div className="flex min-w-0 items-center gap-3 text-left">
                    <FileText className="h-5 w-5 shrink-0 text-emerald-300" />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-white">
                        {selectedFile.length === 1 ? selectedFile[0].name : selectedFile.length + ' photos'}
                      </p>
                      <p className="text-xs text-emerald-200/80">
                        {(selectedFile.reduce((sum, f) => sum + f.size, 0) / 1024).toFixed(1)} KB
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedFile(null)
                      if (fileInputRef.current) fileInputRef.current.value = ''
                    }}
                    className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10"
                    title="Remove file"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              )}
              <button
                type="submit"
                disabled={!selectedFile || submitting}
                className="neon-btn inline-flex items-center justify-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold text-white disabled:opacity-40"
              >
                Build Lesson
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          )}
        </form>

        {/* Quick Topic Chips */}
        <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
          {EXAMPLE_TOPICS.map((ex) => (
            <button
              key={ex}
              onClick={() => {
                setInputMode('topic')
                setTopic(ex)
                handleSubmit(null, ex)
              }}
              className="rounded-full border border-white/15 bg-black/25 px-3.5 py-1.5 text-xs font-medium text-slate-200 transition hover:border-emerald-400/50 hover:text-white"
            >
              {ex}
            </button>
          ))}
        </div>
      </section>

      {/* Saved Lessons */}
      {recentLessons.length > 0 && (
        <section id="recent-lessons" className="mx-auto mt-20 max-w-6xl">
          <h2 className="mb-5 text-xl font-bold text-white">Your Lessons</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {recentLessons.map((l) => (
              <div
                key={l.id}
                className="glass-card glass-card-hover flex flex-col justify-between rounded-2xl p-5"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {l.is_demo && <DemoLessonBadge compact />}
                      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/25 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold text-emerald-200">
                        <Globe className="h-2.5 w-2.5" />
                        {getLanguageLabel(l.video_language)}
                      </span>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        onDeleteLesson(l.id)
                      }}
                      className="rounded-lg p-1.5 text-slate-400 transition hover:bg-rose-500/15 hover:text-rose-300"
                      title="Delete lesson"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <h3 className="mt-3 text-base font-bold text-white line-clamp-2">
                    {l.title}
                  </h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-300 line-clamp-2">
                    {l.summary}
                  </p>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-white/10 pt-3.5">
                  <div className="flex items-center gap-3 text-[11px] text-slate-300">
                    <span className="inline-flex items-center gap-1">
                      <Layers className="h-3 w-3 text-emerald-300" />
                      {l.segment_count} chapters
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Clock className="h-3 w-3 text-sky-300" />
                      {formatDurationLabel(l.total_duration_seconds)}
                    </span>
                  </div>
                  <button
                    onClick={() => onOpenLesson(l.id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-500/20 px-3 py-1.5 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-500/30"
                  >
                    <Play className="h-3 w-3" />
                    Open
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </main>
  )
}
