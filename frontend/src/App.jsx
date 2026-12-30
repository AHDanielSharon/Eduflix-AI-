import React, { useEffect, useRef, useState } from 'react'
import { api } from './api/client'
import Navbar from './components/Navbar'
import Footer from './components/Footer'
import ProgressPipeline from './components/ProgressPipeline'
import HomePage from './pages/HomePage'
import LessonPage from './pages/LessonPage'

export default function App() {
  const [view, setView] = useState('home') // home | generating | lesson
  const [configStatus, setConfigStatus] = useState(null)
  const [recentLessons, setRecentLessons] = useState([])
  const [activeJob, setActiveJob] = useState(null)
  const [activeLesson, setActiveLesson] = useState(null)
  const [error, setError] = useState('')
  const [preview, setPreview] = useState([])
  const uploadId = useRef(0)
  const pendingUpload = useRef(null)
  const pollRef = useRef(null)

  const loadBootstrap = async () => {
    try {
      const [status, lessons] = await Promise.all([
        api.getConfigStatus(),
        api.listLessons(),
      ])
      setConfigStatus(status)
      setRecentLessons(lessons)
    } catch (err) {
      setError(`Backend connection issue: ${err.message}. Make sure FastAPI is running on port 8000.`)
    }
  }

  useEffect(() => {
    loadBootstrap()
    // Auto-open shared class lesson links (?lesson=<id>)
    const params = new URLSearchParams(window.location.search)
    const sharedId = params.get('lesson')
    if (sharedId) {
      handleOpenLesson(sharedId)
    }
    return () => {
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }, [])

  const stopPolling = () => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }

  const startOptimisticProgress = (label, language) => {
    stopPolling()
    const startedAt = Date.now()
    setActiveJob({
      id: 'pending',
      topic: label,
      mode: 'live',
      language,
      status: 'running',
      stage: 'understanding_topic',
      stage_label: 'Uploading & reading document...',
      progress_pct: 12,
      logs: [{ stage: 'upload', message: `Sending '${label}' to EDUFLIX AI...` }],
    })
    setView('generating')
    window.scrollTo({ top: 0, behavior: 'smooth' })

    const milestones = [
      [2, 24, 'understanding_topic', 'Analyzing content & extracting topics...'],
      [5, 44, 'searching_sources', 'Searching matching educational videos...'],
      [9, 64, 'checking_relevance', 'Checking relevance & language accuracy...'],
      [14, 78, 'selecting_segments', 'Preparing chapter playback windows...'],
      [20, 88, 'arranging_lesson', 'Organizing lesson sequence...'],
      [28, 93, 'preparing_player', 'Finalizing lesson & document index...'],
    ]

    pollRef.current = setInterval(() => {
      const elapsedSec = Math.floor((Date.now() - startedAt) / 1000)
      let current = milestones[0]
      for (const m of milestones) {
        if (elapsedSec >= m[0]) current = m
      }
      setActiveJob((prev) => {
        if (!prev || prev.id !== 'pending') return prev
        return {
          ...prev,
          stage: current[2],
          stage_label: `${current[3]} (${elapsedSec}s)`,
          progress_pct: current[1],
        }
      })
    }, 600)
  }

  const handleGoHome = () => {
    uploadId.current++
    pendingUpload.current = null
    setPreview([])
    stopPolling()
    setView('home')
    setError('')
    loadBootstrap()
  }

  const handleOpenLesson = async (lessonId) => {
    stopPolling()
    setError('')
    try {
      const detail = await api.getLesson(lessonId)
      setActiveLesson(detail)
      setView('lesson')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (err) {
      setError(err.message)
    }
  }

  const handleDeleteLesson = async (lessonId) => {
    try {
      await api.deleteLesson(lessonId)
      setRecentLessons((prev) => prev.filter((l) => l.id !== lessonId))
    } catch (err) {
      setError(err.message)
    }
  }

  const pollJobUntilDone = (jobId, extra = {}) => {
    pollRef.current = setInterval(async () => {
      try {
        const latest = await api.getJob(jobId)
        setActiveJob({ ...latest, fromNotes: Boolean(extra.autoTeach) })
        if (latest.status === 'completed' && latest.lesson_id) {
          stopPolling()
          const detail = await api.getLesson(latest.lesson_id)
          if (extra.autoTeach) pendingUpload.current = null
          setActiveLesson({ ...detail, ...extra })
          setView('lesson')
          loadBootstrap()
        } else if (latest.status === 'failed') {
          stopPolling()
        }
      } catch (err) {
        stopPolling()
        if (extra.autoTeach) {
          setActiveJob(prev => ({ ...prev, fromNotes: true, status: 'failed', error_message: err.message }))
        } else setError(err.message)
      }
    }, 350)
  }

  const handleGenerate = async (topic, language = 'en') => {
    setError('')
    startOptimisticProgress(topic, language)
    try {
      const job = await api.generateLesson(topic, 'auto', language)
      stopPolling()
      setActiveJob(job)
      if (job.status === 'completed' && job.lesson_id) {
        const detail = await api.getLesson(job.lesson_id)
        setActiveLesson(detail)
        setView('lesson')
        loadBootstrap()
        return
      }
      pollJobUntilDone(job.id)
    } catch (err) {
      stopPolling()
      setView('home')
      setError(err.message)
    }
  }

  const handleGenerateFromNotes = async (file, language = 'en', session = {}) => {
    pendingUpload.current = { file, language, session }
    setError('')
    const id = ++uploadId.current
    if (!session.searches) setPreview([])
    startOptimisticProgress(file[0]?.name || file.name, language)
    setActiveJob(prev => ({ ...prev, fromNotes: true, progress_pct: 0 }))
    stopPolling()
    try {
      const job = await api.generateFromNotes(file, language, (stage_label, progress_pct) => {
        if (id !== uploadId.current) return
        setActiveJob(prev => ({ ...prev, stage_label, progress_pct,
          stage: progress_pct >= 60 ? 'searching_sources' : 'understanding_topic' }))
      }, videos => {
        if (id === uploadId.current) setPreview(videos)
      }, session)
      if (id !== uploadId.current) return
      setActiveJob({ ...job, fromNotes: true })
      if (job.status === 'failed') throw new Error(job.error_message || 'Unable to analyse these notes.')
      if (job.status === 'completed' && job.lesson_id) {
        const detail = job.lesson || await api.getLesson(job.lesson_id)
        pendingUpload.current = null
        setActiveLesson({ ...detail, autoTeach: true, firstSection: job.firstSection })
        setView('lesson')
        loadBootstrap()
        return
      }
      pollJobUntilDone(job.id, { autoTeach: true, firstSection: job.firstSection })
    } catch (err) {
      if (id !== uploadId.current) return
      stopPolling()
      setActiveJob(prev => ({ ...prev, fromNotes: true, status: 'failed', error_message: err.message }))
    }
  }

  const retryNotes = () => {
    const pending = pendingUpload.current
    if (pending) handleGenerateFromNotes(pending.file, pending.language, pending.session)
  }

  return (
    <div className="min-h-screen text-slate-100">
      <Navbar
        configStatus={configStatus}
        currentView={view}
        onGoHome={handleGoHome}
        onOpenRecent={recentLessons.length > 0}
      />

      {error && (
        <div className="mx-auto mt-4 max-w-4xl px-4">
          <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        </div>
      )}

      {view === 'home' && (
        <HomePage
          configStatus={configStatus}
          recentLessons={recentLessons}
          onGenerate={handleGenerate}
          onGenerateFromNotes={handleGenerateFromNotes}
          onOpenLesson={handleOpenLesson}
          onDeleteLesson={handleDeleteLesson}
        />
      )}

      {view === 'generating' && (
        <main className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
          {activeJob?.fromNotes ? (
            <section className="mx-auto mb-6 max-w-5xl rounded-2xl border border-white/15 bg-slate-950/80 p-5">
              {activeJob.status === 'failed' ? (
                <div role="alert">
                  <h1 className="text-lg font-bold">Your upload is still here</h1>
                  <p className="my-2 text-sm text-slate-200">{activeJob.error_message}</p>
                  <p className="mb-4 text-sm text-slate-300">Keep this tab open. Retry reuses completed pages and keeps your previews.</p>
                  <button onClick={retryNotes} className="neon-btn rounded-xl px-5 py-3 text-sm font-bold">Retry with these notes</button>
                </div>
              ) : (
                <>
              <div className="flex items-center gap-3">
                <span className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-emerald-400 border-t-transparent" />
                <h1 className="truncate text-lg font-bold">Building your lesson · {activeJob.topic}</h1>
              </div>
              <p role="status" className="mt-2 text-sm text-emerald-200">{activeJob.stage_label}</p>
              <p className="mt-2 text-sm text-slate-300">Your full chapter list and AI lesson will open automatically.</p>
                </>
              )}
            </section>
          ) : <ProgressPipeline job={activeJob} />}
          {activeJob?.fromNotes && preview.length > 0 && (
            <section className="mx-auto max-w-5xl">
              <h2 className="text-lg font-bold">YouTube previews · {preview.length} available so far</h2>
              <p className="mb-4 mt-1 text-sm text-slate-300">Open a preview in another tab while the rest of your notes are processed.</p>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {preview.map(video => (
                  <a key={video.id} href={'https://www.youtube.com/watch?v=' + encodeURIComponent(video.id)}
                    target="_blank" rel="noopener noreferrer"
                    className="glass-card rounded-xl p-3 text-sm hover:text-emerald-300">
                    <div className="mb-2 truncate text-xs font-semibold text-emerald-300" title={video.subject}>
                      Page {video.page} · {video.subject}
                    </div>
                    <img alt="" className="mb-2 aspect-video w-full rounded-lg object-cover"
                      src={'https://i.ytimg.com/vi/' + video.id + '/mqdefault.jpg'} />
                    <strong className="line-clamp-2">{video.title}</strong>
                    <span className="text-xs text-slate-400">{video.channel}</span>
                  </a>
                ))}
              </div>
            </section>
          )}
          {activeJob?.status === 'failed' && (
            <div className="mt-6 text-center">
              <button
                onClick={handleGoHome}
                className="neon-btn rounded-xl px-6 py-2.5 text-sm font-semibold text-white"
              >
                Back to Home
              </button>
            </div>
          )}
        </main>
      )}

      {view === 'lesson' && activeLesson && (
        <LessonPage lesson={activeLesson} onGoHome={handleGoHome} />
      )}

      <Footer />
    </div>
  )
}
