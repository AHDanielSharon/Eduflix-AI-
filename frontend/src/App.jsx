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

  const handleGoHome = () => {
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

  const pollJobUntilDone = (jobId) => {
    pollRef.current = setInterval(async () => {
      try {
        const latest = await api.getJob(jobId)
        setActiveJob(latest)
        if (latest.status === 'completed' && latest.lesson_id) {
          stopPolling()
          const detail = await api.getLesson(latest.lesson_id)
          setActiveLesson(detail)
          setView('lesson')
          loadBootstrap()
        } else if (latest.status === 'failed') {
          stopPolling()
        }
      } catch (err) {
        stopPolling()
        setError(err.message)
      }
    }, 350)
  }

  const handleGenerate = async (topic, language = 'en') => {
    stopPolling()
    setError('')
    try {
      const job = await api.generateLesson(topic, 'auto', language)
      setActiveJob(job)
      setView('generating')
      window.scrollTo({ top: 0, behavior: 'smooth' })
      pollJobUntilDone(job.id)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleGenerateFromNotes = async (file, language = 'en') => {
    stopPolling()
    setError('')
    try {
      const job = await api.generateFromNotes(file, language)
      setActiveJob(job)
      setView('generating')
      window.scrollTo({ top: 0, behavior: 'smooth' })
      pollJobUntilDone(job.id)
    } catch (err) {
      setError(err.message)
    }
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
          <ProgressPipeline job={activeJob} />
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
