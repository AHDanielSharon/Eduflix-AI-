import React, { useEffect, useState } from 'react'
import {
  PlayCircle,
  HelpCircle,
  ShieldCheck,
  Clock,
  Layers,
  AlertTriangle,
  ArrowLeft,
  Globe,
  Share2,
  Check,
  Bookmark,
  Trash2,
  Play,
  Shuffle,
  Sparkles,
} from 'lucide-react'
import VideoPlayer from '../components/VideoPlayer'
import AiTutorPanel from '../components/AiTutorPanel'
import QuizPanel from '../components/QuizPanel'
import FlashcardsPanel from '../components/FlashcardsPanel'
import RevisionVideoPlayer from '../components/RevisionVideoPlayer'
import SourceReviewModal from '../components/SourceReviewModal'
import { DemoLessonBadge } from '../components/ApiStatusBanner'
import { api } from '../api/client'
import { formatTime, formatDurationLabel, difficultyBadgeStyle, getLanguageLabel } from '../utils/format'

const TABS = [
  { key: 'learn', label: 'Videos & AI Tutor', icon: PlayCircle },
  { key: 'revision', label: 'AI Revision Video', icon: Sparkles },
  { key: 'quiz', label: 'MCQs & Practice Quiz', icon: HelpCircle },
  { key: 'flashcards', label: 'Flashcards', icon: Layers },
]

export default function LessonPage({ lesson: initialLesson, onGoHome }) {
  const [lesson, setLesson] = useState(initialLesson)
  const [activeIndex, setActiveIndex] = useState(0)
  const [activeTab, setActiveTab] = useState(initialLesson.segments?.length ? 'learn' : 'revision')
  const [showSources, setShowSources] = useState(false)
  const [seekTarget, setSeekTarget] = useState(null)
  const [bookmarks, setBookmarks] = useState([])
  const [copiedShare, setCopiedShare] = useState(false)
  const [swapping, setSwapping] = useState(false)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    setLesson(initialLesson)
    setActiveIndex(0)
    api
      .listBookmarks(initialLesson.id)
      .then((data) => setBookmarks(data))
      .catch(() => {})
  }, [initialLesson.id])

  const segments = lesson?.segments || []
  const activeSegment = segments[activeIndex]
  const uniqueVideos = new Set(segments.map(segment => segment.video_id))
  const alternatives = new Map()
  for (const candidate of lesson.candidates || []) {
    if (candidate.status !== 'selected' || !candidate.embeddable || uniqueVideos.has(candidate.video_id)) continue
    const key = candidate.subtopic_title
    if (!alternatives.has(key)) alternatives.set(key, [])
    alternatives.get(key).push(candidate)
    uniqueVideos.add(candidate.video_id)
  }

  const fallbackLessonContext = {
    topic: lesson.topic || lesson.title || '',
    title: lesson.title || '',
    summary: lesson.summary || '',
    source_notes_text: lesson.source_notes_text || '',
    video_language: lesson.video_language || 'en',
    is_demo: Boolean(lesson.is_demo),
    segments: segments.map((s) => ({
      video_id: s.video_id,
      video_title: s.video_title,
      channel_name: s.channel_name,
      chapter_title: s.chapter_title,
      subtopic_title: s.subtopic_title,
      difficulty: s.difficulty,
      summary: s.summary,
      key_points: s.key_points || [],
      transcript_snippet: s.transcript_snippet || '',
    })),
  }

  const flashNotice = (msg) => {
    setNotice(msg)
    setTimeout(() => setNotice(''), 2800)
  }

  const handleShare = async () => {
    const shareUrl = `${window.location.origin}/?lesson=${lesson.id}`
    try {
      await navigator.clipboard.writeText(shareUrl)
      setCopiedShare(true)
      setTimeout(() => setCopiedShare(false), 2200)
    } catch {
      prompt('Copy this share link:', shareUrl)
    }
  }

  const handleJumpToTimestamp = (seconds, chapterIdx = null) => {
    const targetIdx =
      chapterIdx !== null && chapterIdx >= 0 && chapterIdx < segments.length
        ? chapterIdx
        : activeIndex
    const targetSeg = segments[targetIdx]
    setActiveIndex(targetIdx)
    setActiveTab('learn')
    setSeekTarget({
      seconds,
      videoId: targetSeg?.video_id || null,
      nonce: Date.now(),
    })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleSaveBookmark = async (payload) => {
    const created = await api.createBookmark(lesson.id, payload)
    setBookmarks((prev) => [...prev, created])
    flashNotice(`Bookmark saved at ${formatTime(payload.timestamp_seconds)}`)
  }

  const handleDeleteBookmark = async (bmId) => {
    await api.deleteBookmark(lesson.id, bmId)
    setBookmarks((prev) => prev.filter((b) => b.id !== bmId))
  }

  const handleSwapVideo = async (segmentId) => {
    setSwapping(true)
    try {
      const updatedLesson = await api.swapSegmentVideo(lesson.id, segmentId)
      setLesson(updatedLesson)
      flashNotice('Swapped to the next best verified video!')
    } catch (err) {
      flashNotice(err.message || 'No alternative video available to swap.')
    } finally {
      setSwapping(false)
    }
  }

  const handleSaveFlashcard = async (payload) => {
    await api.createFlashcard(lesson.id, payload)
    flashNotice('Saved to Flashcards deck!')
  }

  const handleWatchChapterFromQuiz = (chapterIdx) => {
    setActiveIndex(chapterIdx)
    setActiveTab('learn')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <main className="mx-auto max-w-[1440px] animate-fadeIn px-4 pb-20 pt-6 sm:px-6 lg:px-10">
      {/* Header */}
      <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <button
            onClick={onGoHome}
            className="mb-3 inline-flex items-center gap-1.5 text-xs font-medium text-slate-300 transition hover:text-emerald-300"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to all lessons
          </button>

          <div className="flex flex-wrap items-center gap-2">
            {lesson.is_demo && <DemoLessonBadge />}
            <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/30 bg-emerald-500/15 px-3 py-1 text-xs font-semibold text-emerald-200">
              <Globe className="h-3.5 w-3.5" />
              {getLanguageLabel(lesson.video_language)}
            </span>
            <span className="rounded-full border border-white/15 bg-black/30 px-3 py-1 text-xs text-slate-200">
              {lesson.difficulty_range}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-white/15 bg-black/30 px-3 py-1 text-xs text-slate-200">
              <Clock className="h-3.5 w-3.5 text-emerald-300" />
              {formatDurationLabel(lesson.total_duration_seconds)}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-white/15 bg-black/30 px-3 py-1 text-xs text-slate-200">
              <Layers className="h-3.5 w-3.5 text-teal-300" />
              {uniqueVideos.size} distinct videos including alternatives
            </span>
          </div>

          <h1 className="mt-3 text-2xl font-extrabold text-white sm:text-3xl">
            {lesson.title}
          </h1>
          <p className="mt-1.5 max-w-3xl text-sm leading-relaxed text-slate-300">
            {lesson.summary}
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          <button
            onClick={handleShare}
            className="inline-flex items-center gap-2 rounded-2xl border border-emerald-400/35 bg-emerald-500/15 px-4 py-2.5 text-xs font-semibold text-emerald-100 transition hover:bg-emerald-500/25"
          >
            {copiedShare ? <Check className="h-4 w-4 text-emerald-300" /> : <Share2 className="h-4 w-4" />}
            {copiedShare ? 'Link Copied!' : 'Share Lesson'}
          </button>
          <button
            onClick={() => setShowSources(true)}
            className="flex shrink-0 items-center gap-2 rounded-2xl border border-white/15 bg-black/35 px-4 py-2.5 text-xs font-semibold text-slate-200 transition hover:border-emerald-400/40 hover:bg-black/50"
          >
            <ShieldCheck className="h-4 w-4 text-emerald-300" />
            Sources ({lesson.candidates?.length || 0})
          </button>
        </div>
      </div>

      {/* Transient toast notice */}
      {notice && (
        <div className="mb-4 rounded-xl border border-emerald-400/35 bg-emerald-950/60 px-4 py-2.5 text-xs font-medium text-emerald-100">
          {notice}
        </div>
      )}

      {/* Warnings */}
      {lesson.warnings && lesson.warnings.length > 0 && (
        <div className="mb-6 space-y-2">
          {lesson.warnings.map((w, idx) => (
            <div
              key={idx}
              className="flex items-start gap-2.5 rounded-2xl border border-amber-400/30 bg-amber-950/40 px-4 py-3 text-xs text-amber-200"
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
              <span>{w}</span>
            </div>
          ))}
        </div>
      )}

      {lesson.source_notes_text && lesson.subtopics?.length > 0 && (
        <details className="mb-5 rounded-2xl border border-white/15 bg-slate-950/70 p-4">
          <summary className="cursor-pointer text-sm font-semibold text-emerald-200">
            Browse {lesson.subtopics.length} topics &middot; {segments.length} matched chapters &middot; {uniqueVideos.size} distinct videos
          </summary>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            {lesson.subtopics.map((sub, i) => {
              const index = segments.findIndex(seg => seg.subtopic_title === sub.title)
              const segment = segments[index]
              return (
                <div key={sub.id || i} className="rounded-xl border border-white/10 bg-black/20 p-3">
                  <h3 className="text-sm font-bold">{i + 1}. {sub.title}</h3>
                  <p className="mt-1 text-xs text-slate-300">{sub.key_concepts?.join(' / ')}</p>
                  {segment ? (
                    <button type="button" className="mt-2 block text-left text-sm text-emerald-300 hover:underline"
                      onClick={() => {
                        setActiveIndex(index)
                        setActiveTab('learn')
                        requestAnimationFrame(() => document.getElementById('lesson-player')?.scrollIntoView({ block: 'center' }))
                      }}>
                      Play &middot; {segment.video_title}
                    </button>
                  ) : (
                    <a className="mt-2 block text-sm text-amber-200 hover:underline" target="_blank" rel="noopener noreferrer"
                      href={'https://www.youtube.com/results?search_query=' + encodeURIComponent(sub.search_query || sub.title)}>
                      No verified match &middot; Search YouTube
                    </a>
                  )}
                  {alternatives.get(sub.title)?.map(video => (
                    <a key={video.video_id} className="mt-2 block text-xs text-sky-200 hover:underline"
                      target="_blank" rel="noopener noreferrer"
                      href={'https://www.youtube.com/watch?v=' + encodeURIComponent(video.video_id)}>
                      Alternative &middot; {video.title}
                    </a>
                  ))}
                </div>
              )
            })}
          </div>
        </details>
      )}

      {lesson.source_notes_text && (
        <details className="mb-5 rounded-xl border border-white/10 bg-black/20 p-4">
          <summary className="cursor-pointer text-sm text-slate-200">Read extracted notes</summary>
          <div className="mt-3 max-h-96 overflow-y-auto whitespace-pre-wrap text-sm leading-6 text-slate-200">
            {lesson.source_notes_text}
          </div>
        </details>
      )}

      {/* Navigation Tabs */}
      <div className="mb-6 flex flex-wrap gap-2 border-b border-white/10 pb-3">
        {TABS.map((tab) => {
          const Icon = tab.icon
          const active = activeTab === tab.key
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-xs font-semibold transition sm:text-sm ${
                active
                  ? 'neon-btn text-white'
                  : 'border border-white/15 bg-black/30 text-slate-200 hover:bg-white/10 hover:text-white'
              }`}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </button>
          )
        })}
      </div>

      {/* Tab Content */}
      {activeTab === 'learn' && (
        <div className="grid gap-6 xl:grid-cols-12">
          {/* Left: Video Player + Bookmarks + Chapters */}
          <div id="lesson-player" className="space-y-6 xl:col-span-8">
            <VideoPlayer
              lesson={lesson}
              segments={segments}
              activeIndex={activeIndex}
              onSelectSegment={setActiveIndex}
              seekTarget={seekTarget}
              onSaveBookmark={handleSaveBookmark}
              onSwapVideo={handleSwapVideo}
              swapping={swapping}
            />

            {/* Saved Bookmarks */}
            {bookmarks.length > 0 && (
              <div className="glass-card rounded-3xl p-5">
                <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-white">
                  <Bookmark className="h-4 w-4 text-emerald-300" />
                  Saved Bookmarks ({bookmarks.length})
                </h2>
                <div className="grid gap-2 sm:grid-cols-2">
                  {bookmarks.map((bm) => (
                    <div
                      key={bm.id}
                      className="flex items-center justify-between gap-2 rounded-xl border border-white/10 bg-black/30 px-3 py-2"
                    >
                      <button
                        type="button"
                        onClick={() => handleJumpToTimestamp(bm.timestamp_seconds, bm.chapter_index)}
                        className="flex min-w-0 flex-1 items-center gap-2 text-left"
                      >
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-md bg-emerald-500/20 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-200">
                          <Play className="h-2.5 w-2.5 fill-current" />
                          {formatTime(bm.timestamp_seconds)}
                        </span>
                        <span className="truncate text-xs text-slate-200">
                          {bm.note || bm.chapter_title}
                        </span>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteBookmark(bm.id)}
                        className="rounded-md p-1 text-slate-400 hover:text-rose-300"
                        title="Delete bookmark"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Chapter List */}
            <div className="glass-card rounded-3xl p-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-base font-bold text-white">Lesson Chapters</h2>
                <span className="text-xs text-slate-300">
                  {lesson.coverage_report?.covered_count ?? segments.length} /{' '}
                  {lesson.coverage_report?.total_subtopics ?? lesson.subtopics?.length ?? segments.length}{' '}
                  topics with a video match
                </span>
              </div>
              <div className="space-y-2">
                {lesson.subtopics?.filter(sub => !sub.is_covered).map(sub => (
                  <a key={sub.title} className="block rounded-xl border border-white/10 p-3 text-sm text-sky-200"
                    href={'https://www.youtube.com/results?search_query=' + encodeURIComponent(sub.search_query || sub.title)}
                    target="_blank" rel="noopener noreferrer">
                    {sub.title} · No verified match. Search YouTube
                  </a>
                ))}
                {segments.map((seg, idx) => {
                  const isActive = idx === activeIndex
                  return (
                    <div
                      key={seg.id}
                      className={`flex items-start justify-between gap-3 rounded-2xl border p-3.5 transition ${
                        isActive
                          ? 'border-emerald-400/55 bg-emerald-500/15 shadow-lg'
                          : 'border-white/10 bg-black/25 hover:border-white/25 hover:bg-black/35'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => setActiveIndex(idx)}
                        className="flex min-w-0 flex-1 items-start gap-3 text-left"
                      >
                        <span
                          className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-xs font-bold ${
                            isActive ? 'bg-emerald-500 text-white' : 'bg-black/45 text-slate-300'
                          }`}
                        >
                          {idx + 1}
                        </span>
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <p className={`text-sm font-semibold ${isActive ? 'text-white' : 'text-slate-100'}`}>
                              {seg.chapter_title}
                            </p>
                            <span
                              className={`rounded-full border px-2 py-0.5 text-[10px] font-medium uppercase ${difficultyBadgeStyle(
                                seg.difficulty
                              )}`}
                            >
                              {seg.difficulty}
                            </span>
                          </div>
                          <p className="mt-0.5 line-clamp-1 text-xs text-slate-300">
                            {seg.subtopic_title} • {seg.channel_name}
                          </p>
                        </div>
                      </button>
                      <div className="flex shrink-0 items-center gap-2">
                        <button
                          type="button"
                          disabled={swapping}
                          onClick={() => handleSwapVideo(seg.id)}
                          title="Swap video"
                          className="rounded-lg border border-white/10 bg-black/35 p-1.5 text-slate-300 transition hover:border-emerald-400/50 hover:text-emerald-200 disabled:opacity-40"
                        >
                          <Shuffle className="h-3.5 w-3.5" />
                        </button>
                        <div className="text-right text-[11px] text-slate-300">
                          <p className="font-mono font-medium">
                            {formatTime(seg.start_seconds)}–{formatTime(seg.end_seconds)}
                          </p>
                          <p className="text-[10px] text-slate-400">
                            Score {Number(seg.relevance_score || 0).toFixed(0)}
                          </p>
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>

          {/* Right: AI Teaching Assistant */}
          <div className="xl:col-span-4">
            <div className="xl:sticky xl:top-24">
              <AiTutorPanel
                lessonId={lesson.id}
                lessonTitle={lesson.title}
                lessonContext={fallbackLessonContext}
                activeChapterIndex={activeIndex}
                activeChapterTitle={activeSegment?.chapter_title}
                isDemo={lesson.is_demo}
                bookmarks={bookmarks}
                onJumpToTimestamp={(sec, videoIdx) =>
                  handleJumpToTimestamp(sec, videoIdx !== null && videoIdx !== undefined ? videoIdx : activeIndex)
                }
                onSaveFlashcard={handleSaveFlashcard}
              />
            </div>
          </div>
        </div>
      )}

      <div hidden={activeTab !== 'revision'}>
        <RevisionVideoPlayer
          visible={activeTab === 'revision'}
          autoTeach={initialLesson.autoTeach}
          firstSection={initialLesson.firstSection}
          firstTopic={initialLesson.subtopics?.[0]}
          key={lesson.id}
          lessonId={lesson.id}
          lessonContext={fallbackLessonContext}
          topic={lesson.topic}
        />
      </div>

      {activeTab === 'quiz' && (
        <QuizPanel
          lessonId={lesson.id}
          lessonContext={fallbackLessonContext}
          segments={segments}
          onWatchChapter={handleWatchChapterFromQuiz}
        />
      )}

      {activeTab === 'flashcards' && (
        <FlashcardsPanel lessonId={lesson.id} lessonContext={fallbackLessonContext} />
      )}

      {showSources && (
        <SourceReviewModal
          candidates={lesson.candidates || []}
          onClose={() => setShowSources(false)}
        />
      )}
    </main>
  )
}
