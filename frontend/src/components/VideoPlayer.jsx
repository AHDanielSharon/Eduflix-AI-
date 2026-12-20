import React, { useEffect, useRef, useState } from 'react'
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
  Maximize2,
  ExternalLink,
  Clock,
  Sparkles,
  Volume2,
  AlertTriangle,
  BookmarkPlus,
  Shuffle,
  Check,
} from 'lucide-react'
import { formatTime, difficultyBadgeStyle } from '../utils/format'

const SPEEDS = [0.75, 1, 1.25, 1.5, 2]

export default function VideoPlayer({
  lesson,
  segments = [],
  activeIndex,
  onSelectSegment,
  seekTarget = null,
  onSaveBookmark,
  onSwapVideo,
  swapping = false,
}) {
  const segment = segments[activeIndex]
  const containerRef = useRef(null)
  const ytPlayerRef = useRef(null)
  const pendingSeekRef = useRef(null)
  const ytMountId = useRef(`yt-player-${Math.random().toString(36).slice(2)}`)

  const [isPlaying, setIsPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [elapsedInSegment, setElapsedInSegment] = useState(0)
  const [autoAdvancePrompt, setAutoAdvancePrompt] = useState(false)
  const [ytReady, setYtReady] = useState(false)
  const [showBmInput, setShowBmInput] = useState(false)
  const [bmNote, setBmNote] = useState('')
  const [bmSaved, setBmSaved] = useState(false)

  const segDuration = Math.max(
    1,
    segment?.duration_seconds || (segment?.end_seconds - segment?.start_seconds) || 180
  )
  const isRealEmbed =
    Boolean(segment) &&
    !segment.is_demo &&
    segment.embeddable !== false &&
    segment.source_type === 'youtube' &&
    segment.video_id &&
    !segment.video_id.startsWith('DEMO-')

  // Reset segment state on chapter change
  useEffect(() => {
    setElapsedInSegment(0)
    setAutoAdvancePrompt(false)
    setIsPlaying(false)
  }, [activeIndex, segment?.video_id])

  // Load YouTube IFrame API when a real embeddable YouTube segment is active
  useEffect(() => {
    if (!isRealEmbed || !segment) return

    let cancelled = false
    const mountPlayer = () => {
      if (cancelled || !window.YT || !window.YT.Player) return
      if (ytPlayerRef.current && ytPlayerRef.current.destroy) {
        try {
          ytPlayerRef.current.destroy()
        } catch {
          // ignore
        }
      }
      const initialStart =
        pendingSeekRef.current !== null && pendingSeekRef.current.videoId === segment.video_id
          ? pendingSeekRef.current.seconds
          : segment.start_seconds || 0

      ytPlayerRef.current = new window.YT.Player(ytMountId.current, {
        videoId: segment.video_id,
        playerVars: {
          start: initialStart,
          end: segment.end_seconds || undefined,
          rel: 0,
          modestbranding: 1,
          autoplay: pendingSeekRef.current ? 1 : 0,
        },
        events: {
          onReady: (e) => {
            if (cancelled) return
            setYtReady(true)
            e.target.setPlaybackRate(speed)
            if (
              pendingSeekRef.current !== null &&
              pendingSeekRef.current.videoId === segment.video_id
            ) {
              const targetSec = pendingSeekRef.current.seconds
              pendingSeekRef.current = null
              try {
                e.target.seekTo(targetSec, true)
                e.target.playVideo?.()
                setElapsedInSegment(Math.min(segDuration, targetSec))
                setIsPlaying(true)
              } catch {
                // ignore
              }
            }
          },
          onStateChange: (e) => {
            if (cancelled) return
            if (e.data === window.YT.PlayerState.PLAYING) {
              setIsPlaying(true)
            } else if (e.data === window.YT.PlayerState.PAUSED) {
              setIsPlaying(false)
            } else if (e.data === window.YT.PlayerState.ENDED) {
              setIsPlaying(false)
              if (activeIndex < segments.length - 1) {
                setAutoAdvancePrompt(true)
                onSelectSegment(activeIndex + 1)
              }
            }
          },
        },
      })
    }

    if (window.YT && window.YT.Player) {
      mountPlayer()
    } else {
      const existing = document.querySelector('script[src="https://www.youtube.com/iframe_api"]')
      if (!existing) {
        const tag = document.createElement('script')
        tag.src = 'https://www.youtube.com/iframe_api'
        document.body.appendChild(tag)
      }
      const prevCallback = window.onYouTubeIframeAPIReady
      window.onYouTubeIframeAPIReady = () => {
        if (prevCallback) prevCallback()
        mountPlayer()
      }
    }

    return () => {
      cancelled = true
    }
  }, [isRealEmbed, segment?.video_id, segment?.start_seconds, segment?.end_seconds])

  // Track real YouTube segment progress
  useEffect(() => {
    if (!isRealEmbed || !isPlaying) return
    const timer = setInterval(() => {
      const player = ytPlayerRef.current
      if (!player || !player.getCurrentTime) return
      const cur = player.getCurrentTime()
      const rel = Math.max(0, cur - (segment.start_seconds || 0))
      setElapsedInSegment(Math.min(segDuration, rel))
      if (segment.end_seconds && cur >= segment.end_seconds - 0.5) {
        player.pauseVideo?.()
        setIsPlaying(false)
        if (activeIndex < segments.length - 1) {
          setAutoAdvancePrompt(true)
        }
      }
    }, 500)
    return () => clearInterval(timer)
  }, [isRealEmbed, isPlaying, segment, segDuration, activeIndex, segments.length])

  // Demo preview playback timer (clearly labelled as Demo Preview)
  useEffect(() => {
    if (isRealEmbed || !isPlaying) return
    const timer = setInterval(() => {
      setElapsedInSegment((prev) => {
        const next = prev + speed
        if (next >= segDuration) {
          setIsPlaying(false)
          if (activeIndex < segments.length - 1) {
            onSelectSegment(activeIndex + 1)
          }
          return segDuration
        }
        return next
      })
    }, 1000)
    return () => clearInterval(timer)
  }, [isRealEmbed, isPlaying, speed, segDuration, activeIndex, segments.length, onSelectSegment])

  // Jump-to-timestamp across ANY video (works both on current video AND right after switching videos!)
  useEffect(() => {
    if (!seekTarget || seekTarget.seconds === undefined || seekTarget.seconds === null || !segment) return
    const sec = Math.max(0, Number(seekTarget.seconds) || 0)
    const targetVideoId = seekTarget.videoId || segment.video_id
    setElapsedInSegment(Math.min(segDuration, sec))

    if (targetVideoId === segment.video_id && isRealEmbed && ytPlayerRef.current && ytReady && ytPlayerRef.current.seekTo) {
      try {
        ytPlayerRef.current.seekTo(sec, true)
        ytPlayerRef.current.playVideo?.()
        setIsPlaying(true)
        pendingSeekRef.current = null
        return
      } catch {
        // fall through to pending ref
      }
    }
    // Store seek so onReady executes it immediately after the new video finishes mounting
    pendingSeekRef.current = { videoId: targetVideoId, seconds: sec }
  }, [seekTarget?.nonce])

  const getCurrentTimestampSeconds = () => {
    if (isRealEmbed && ytPlayerRef.current && ytPlayerRef.current.getCurrentTime) {
      try {
        return Math.max(0, Math.floor(ytPlayerRef.current.getCurrentTime()))
      } catch {
        // fallback below
      }
    }
    return Math.max(0, Math.floor(elapsedInSegment))
  }

  const handleBookmarkSubmit = async (e) => {
    e.preventDefault()
    if (!onSaveBookmark || !segment) return
    const ts = getCurrentTimestampSeconds()
    await onSaveBookmark({
      segment_id: segment.id,
      chapter_index: activeIndex,
      chapter_title: segment.chapter_title,
      timestamp_seconds: ts,
      note: bmNote.trim(),
    })
    setBmNote('')
    setShowBmInput(false)
    setBmSaved(true)
    setTimeout(() => setBmSaved(false), 2000)
  }

  const handleTogglePlay = () => {
    if (isRealEmbed && ytPlayerRef.current && ytReady) {
      if (isPlaying) {
        ytPlayerRef.current.pauseVideo?.()
      } else {
        ytPlayerRef.current.playVideo?.()
      }
    } else {
      setIsPlaying((p) => !p)
    }
  }

  const handleSpeedChange = (newSpeed) => {
    setSpeed(newSpeed)
    if (isRealEmbed && ytPlayerRef.current?.setPlaybackRate) {
      ytPlayerRef.current.setPlaybackRate(newSpeed)
    }
  }

  const handleFullscreen = () => {
    if (containerRef.current?.requestFullscreen) {
      containerRef.current.requestFullscreen()
    }
  }

  const handleRestartLesson = () => {
    onSelectSegment(0)
    setElapsedInSegment(0)
    setIsPlaying(false)
    if (isRealEmbed && ytPlayerRef.current?.seekTo) {
      ytPlayerRef.current.seekTo(segments[0]?.start_seconds || 0, true)
    }
  }

  const progressPct = Math.min(100, (elapsedInSegment / segDuration) * 100)

  if (!segment) {
    return (
      <div className="glass-card rounded-3xl p-10 text-center text-slate-400">
        No playable segments found for this lesson.
      </div>
    )
  }

  return (
    <div ref={containerRef} className="glass-card overflow-hidden rounded-3xl border border-white/15">
      {/* Screen Area */}
      <div className="relative aspect-video w-full bg-black">
        {isRealEmbed ? (
          <div id={ytMountId.current} className="h-full w-full" />
        ) : (
          /* Clearly labelled interactive Demonstration Preview Player */
          <div className="relative flex h-full w-full flex-col justify-between overflow-hidden bg-gradient-to-br from-[#070d24] via-[#0c1435] to-[#1a0f33] p-6 sm:p-8">
            <div className="pointer-events-none absolute -right-16 -top-16 h-64 w-64 rounded-full bg-purple-600/20 blur-3xl" />
            <div className="pointer-events-none absolute -bottom-20 -left-16 h-64 w-64 rounded-full bg-sky-500/20 blur-3xl" />

            <div className="relative z-10 flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/35 bg-amber-500/15 px-3 py-1 text-[11px] font-semibold text-amber-200">
                <Sparkles className="h-3.5 w-3.5" />
                Demo Preview Player — Sample Segment
              </span>
              <span
                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase ${difficultyBadgeStyle(
                  segment.difficulty
                )}`}
              >
                {segment.difficulty}
              </span>
            </div>

            <div className="relative z-10 my-auto max-w-2xl space-y-3">
              <p className="text-xs font-semibold uppercase tracking-widest text-sky-400">
                Chapter {activeIndex + 1} of {segments.length} • {segment.subtopic_title}
              </p>
              <h3 className="text-xl font-bold leading-snug text-white sm:text-3xl">
                {segment.chapter_title}
              </h3>
              <p className="text-sm leading-relaxed text-slate-300">
                {segment.summary}
              </p>
              {segment.transcript_snippet && (
                <div className="mt-2 rounded-2xl border border-white/10 bg-black/35 px-4 py-3 text-xs italic text-slate-200">
                  "{segment.transcript_snippet}"
                </div>
              )}
            </div>

            <div className="relative z-10 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
              <span>
                Selected segment window:{' '}
                <strong className="text-sky-300">
                  {formatTime(segment.start_seconds)} – {formatTime(segment.end_seconds)}
                </strong>
              </span>
              <span className="flex items-center gap-1.5">
                <Volume2 className="h-3.5 w-3.5 text-purple-300" />
                Configure API keys for live YouTube embed playback
              </span>
            </div>
          </div>
        )}

        {autoAdvancePrompt && activeIndex < segments.length - 1 && (
          <div className="absolute bottom-4 right-4 z-20 flex items-center gap-3 rounded-2xl border border-sky-400/40 bg-navy/95 px-4 py-3 shadow-xl backdrop-blur-md">
            <div className="text-xs text-slate-200">
              <p className="font-semibold">Segment complete</p>
              <p className="text-slate-400">Ready for next chapter</p>
            </div>
            <button
              onClick={() => onSelectSegment(activeIndex + 1)}
              className="neon-btn rounded-xl px-3 py-1.5 text-xs font-semibold text-white"
            >
              Next Segment
            </button>
          </div>
        )}
      </div>

      {/* Controls Bar */}
      <div className="space-y-3 border-t border-white/10 bg-navy/90 px-4 py-4 sm:px-6">
        {/* Progress bar */}
        <div className="space-y-1">
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-gradient-to-r from-sky-400 via-indigo-400 to-purple-500 transition-all duration-300"
              style={{ width: `${progressPct}%` }}
            />
          </div>
          <div className="flex items-center justify-between text-[11px] text-slate-400">
            <span>
              Segment elapsed: <strong className="text-slate-200">{formatTime(elapsedInSegment)}</strong> /{' '}
              {formatTime(segDuration)}
            </span>
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3 w-3" />
              Total Lesson: {formatTime(lesson?.total_duration_seconds || 0)}
            </span>
          </div>
        </div>

        {/* Transport buttons */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <button
              onClick={() => activeIndex > 0 && onSelectSegment(activeIndex - 1)}
              disabled={activeIndex === 0}
              className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-200 transition hover:bg-white/10 disabled:opacity-35"
              title="Previous segment"
            >
              <SkipBack className="h-4 w-4" />
            </button>
            <button
              onClick={handleTogglePlay}
              className="neon-btn flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white"
            >
              {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
              {isPlaying ? 'Pause' : 'Play'}
            </button>
            <button
              onClick={() =>
                activeIndex < segments.length - 1 && onSelectSegment(activeIndex + 1)
              }
              disabled={activeIndex >= segments.length - 1}
              className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-200 transition hover:bg-white/10 disabled:opacity-35"
              title="Next segment"
            >
              <SkipForward className="h-4 w-4" />
            </button>
            <button
              onClick={handleRestartLesson}
              className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-300 transition hover:bg-white/10"
              title="Restart lesson"
            >
              <RotateCcw className="h-4 w-4" />
            </button>
            {onSaveBookmark && (
              <button
                onClick={() => setShowBmInput((s) => !s)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-400/30 bg-emerald-500/10 px-3 py-2 text-xs font-medium text-emerald-200 transition hover:bg-emerald-500/20"
                title="Bookmark this exact moment"
              >
                {bmSaved ? <Check className="h-3.5 w-3.5" /> : <BookmarkPlus className="h-3.5 w-3.5" />}
                <span className="hidden sm:inline">{bmSaved ? 'Saved' : 'Bookmark'}</span>
              </button>
            )}
          </div>

          <div className="flex items-center gap-2">
            <div className="flex items-center rounded-xl border border-white/10 bg-black/30 p-0.5">
              {SPEEDS.map((s) => (
                <button
                  key={s}
                  onClick={() => handleSpeedChange(s)}
                  className={`rounded-lg px-2 py-1 text-[11px] font-medium transition ${
                    speed === s
                      ? 'bg-sky-500/25 text-sky-200'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {s}x
                </button>
              ))}
            </div>
            <button
              onClick={handleFullscreen}
              className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-300 transition hover:bg-white/10"
              title="Fullscreen"
            >
              <Maximize2 className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Attribution & Active Metadata */}
        <div className="flex flex-col gap-2 rounded-2xl border border-white/10 bg-white/[0.03] p-3.5 sm:flex-row sm:items-center sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <p className="truncate text-sm font-semibold text-white">
                {segment.chapter_title}
              </p>
              {segment.selection_status === 'needs_review' && (
                <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-medium text-amber-300">
                  <AlertTriangle className="h-3 w-3" /> Needs review
                </span>
              )}
            </div>
            <p className="mt-0.5 text-xs text-slate-400">
              Source: <span className="text-slate-200">{segment.video_title}</span> •{' '}
              {segment.channel_name} • Segment {formatTime(segment.start_seconds)}–
              {formatTime(segment.end_seconds)}
            </p>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {onSwapVideo && (
              <button
                type="button"
                disabled={swapping}
                onClick={() => onSwapVideo(segment.id)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-black/30 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-emerald-400/50 hover:text-emerald-200 disabled:opacity-40"
                title="Swap to next best video in the same language"
              >
                <Shuffle className="h-3.5 w-3.5" />
                {swapping ? 'Swapping...' : 'Swap Video'}
              </button>
            )}
            <a
              href={segment.video_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-emerald-400/30 bg-emerald-500/10 px-3 py-1.5 text-xs font-medium text-emerald-200 transition hover:bg-emerald-500/20"
            >
              Original Source
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        </div>

        {showBmInput && (
          <form onSubmit={handleBookmarkSubmit} className="flex items-center gap-2">
            <input
              value={bmNote}
              onChange={(e) => setBmNote(e.target.value)}
              placeholder={`Add note at ${formatTime(getCurrentTimestampSeconds())}...`}
              className="flex-1 rounded-xl border border-white/15 bg-black/45 px-3 py-2 text-xs text-white placeholder-slate-400 focus:border-emerald-400/60 focus:outline-none"
              autoFocus
            />
            <button type="submit" className="neon-btn rounded-xl px-4 py-2 text-xs font-semibold text-white">
              Save
            </button>
          </form>
        )}

        {segment.transition_note && (
          <p className="text-xs text-indigo-300/90">
            <strong className="font-semibold text-indigo-200">Flow:</strong>{' '}
            {segment.transition_note}
          </p>
        )}
      </div>
    </div>
  )
}
