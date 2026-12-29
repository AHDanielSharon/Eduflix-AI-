import { buildSections } from '../api/sections'
import React, { useEffect, useRef, useState } from 'react'
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
  Volume2,
  VolumeX,
  Maximize2,
  Sparkles,
  Loader2,
  ArrowRight,
  Printer,
  RefreshCw,
  Award,
  FlaskConical,
  Table2,
  GitBranch,
  BookOpen,
  Layers,
} from 'lucide-react'
import { api } from '../api/client'
import { formatTime } from '../utils/format'

const SPEEDS = [0.75, 1, 1.25, 1.5, 2]

function sceneIcon(type) {
  switch (type) {
    case 'table':
      return Table2
    case 'diagram':
      return GitBranch
    case 'formula':
      return FlaskConical
    case 'definitions':
      return BookOpen
    case 'flashcard':
      return Layers
    case 'exam_tips':
      return Award
    default:
      return Sparkles
  }
}

export default function RevisionVideoPlayer({ visible = true, autoTeach, firstSection, firstTopic, lessonId, lessonContext = null, topic = '' }) {
  const [opening] = useState(() => {
    if (!autoTeach || !firstTopic?.description) return null
    const narration = firstTopic.description.trim()
    return {
      index: 1, scene_type: 'concepts', title: firstTopic.title, subtitle: 'Start here',
      narration, bullets: firstTopic.key_concepts || [],
      duration_seconds: Math.max(7, Math.ceil(narration.split(/\s+/).length / 2.25)),
    }
  })
  const [storyboard, setStoryboard] = useState(() => opening ? {
    title: topic, scenes: [opening], total_duration_seconds: opening.duration_seconds,
  } : null)
  const openingAudio = useRef(null)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')
  const [sceneIdx, setSceneIdx] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [muted, setMuted] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [revealAnswer, setRevealAnswer] = useState(false)
  const [sceneElapsed, setSceneElapsed] = useState(0)

  const [progress, setProgress] = useState('')
  const [voiceId, setVoiceId] = useState('Kore')
  const [audioStatus, setAudioStatus] = useState('')
  const [audioError, setAudioError] = useState('')
  const [restart, setRestart] = useState(0)
  const parts = useRef([])
  const prefetched = useRef(firstSection)
  const cancelled = useRef(false)
  const stageRef = useRef(null)
  const context = useRef(null)
  const cache = useRef(new Map())
  const position = useRef(0)
  const scenes = storyboard?.scenes || []
  const scene = scenes[sceneIdx]
  const [sceneDuration, setSceneDuration] = useState(1)
  const latestScenes = useRef(scenes)
  latestScenes.current = scenes

  useEffect(() => {
    if (!opening) return
    const timer = setTimeout(() => {
      openingAudio.current = api.narrate(opening.narration, 'Kore').catch(() => null)
    }, 0)
    return () => clearTimeout(timer)
  }, [opening])

  useEffect(() => {
    cancelled.current = false
    return () => {
      cancelled.current = true
      context.current?.close()
      context.current = null
      cache.current.clear()
    }
  }, [])

  const play = () => {
    if (!muted) {
      try {
        context.current ||= new AudioContext()
        context.current.resume().catch(() => {
          setAudioError('Audio is blocked. Allow sound and press Play again.')
          setPlaying(false)
        })
      } catch {
        setAudioError('Audio playback is unavailable on this device.')
        return
      }
    }
    setPlaying(true)
  }

  useEffect(() => {
    position.current = 0
    setSceneElapsed(0)
    setRevealAnswer(false)
    setAudioError('')
    setSceneDuration(scene?.duration_seconds || 1)
  }, [scene, voiceId, muted, restart])

  useEffect(() => {
    setAudioStatus('')
    if (!playing || !scene) return
    let active = true
    let timer
    const nodes = []
    const ctx = context.current
    const recall = scene.scene_type === 'flashcard'
    const next = () => {
      if (!active) return
      clearInterval(timer)
      position.current = 0
      if (sceneIdx + 1 < latestScenes.current.length) setSceneIdx(sceneIdx + 1)
      else setPlaying(false)
    }
    const clock = (now, duration, revealAt) => {
      const start = now()
      const offset = position.current
      setSceneDuration(duration)
      timer = setInterval(() => {
        position.current = offset + (now() - start) * speed
        setSceneElapsed(Math.min(position.current, duration))
        if (recall && position.current >= revealAt) setRevealAnswer(true)
        if (position.current >= duration) next()
      }, 100)
    }
    const load = (text) => {
      const key = voiceId + ':' + text
      const clips = cache.current
      if (!clips.has(key)) {
        if (clips.size >= 10) clips.delete(clips.keys().next().value)
        const prepared = voiceId === 'Kore' && text === opening?.narration && openingAudio.current
        const bytes = prepared ? prepared.then(data => data || api.narrate(text, voiceId)) : api.narrate(text, voiceId)
        if (prepared) openingAudio.current = null
        clips.set(key, bytes
          .then(bytes => ctx.decodeAudioData(bytes))
          .catch(err => { clips.delete(key); throw err }))
      }
      return clips.get(key)
    }
    const start = async () => {
      setAudioError('')
      if (muted) {
        clock(() => performance.now() / 1000, scene.duration_seconds, scene.duration_seconds / 2)
        return
      }
      setAudioStatus('Preparing narration...')
      const [speech, answer] = await Promise.all([
        load(scene.narration), recall ? load(scene.answer) : null,
      ])
      if (!active) return
      setAudioStatus('')
      const revealAt = speech.duration + 4
      const duration = answer ? revealAt + answer.duration : speech.duration
      const schedule = (buffer, at) => {
        const skip = position.current - at
        if (skip >= buffer.duration) return
        const node = ctx.createBufferSource()
        node.buffer = buffer
        node.playbackRate.value = speed
        node.connect(ctx.destination)
        node.start(ctx.currentTime + Math.max(0, -skip) / speed, Math.max(0, skip))
        nodes.push(node)
      }
      schedule(speech, 0)
      if (answer) schedule(answer, revealAt)
      clock(() => ctx.currentTime, duration, revealAt)
      const following = scenes[sceneIdx + 1]
      if (following) {
        load(following.narration).catch(() => {})
        if (following.answer) load(following.answer).catch(() => {})
      }
    }
    start().catch(err => {
      if (!active) return
      setAudioError(err.message)
      setPlaying(false)
    })
    return () => {
      active = false
      clearInterval(timer)
      nodes.forEach(node => node.stop())
    }
  }, [playing, sceneIdx, muted, speed, scene, voiceId, restart])

  const handleGenerate = async () => {
    if (!opening || storyboard?.scenes.length > 1) setPlaying(false)
    setGenerating(true)
    setError('')
    try {
      const saved = parts.current
      setProgress('Preparing your lesson...')
      const load = async index => {
        const ready = index === 0 && await prefetched.current
        if (index === 0) prefetched.current = null
        return ready ? { ...ready, title: topic } : api.generateRevisionVideo(lessonId, lessonContext, index)
      }
      let published = 0
      const publish = (parts, includeGaps = false) => {
        const complete = parts.filter(Boolean)
        setProgress(complete.length + ' of ' + (parts[0]?.section_count || 1) + ' sections ready')
        let end = 0
        while (parts[end]) end++
        if (!includeGaps && end <= published) return
        const visibleParts = includeGaps ? complete : parts.slice(0, end)
        if (!visibleParts.length) return
        let offset = opening ? 1 : 0
        const ordered = visibleParts.flatMap(part => {
          if (part.scenes[0].index !== offset + 1) {
            part.scenes = part.scenes.map((scene, i) => ({ ...scene, index: offset + i + 1 }))
          }
          offset += part.scenes.length
          return part.scenes
        })
        setStoryboard({
          ...parts[0], scenes: opening ? [opening, ...ordered] : ordered,
          total_duration_seconds: (opening?.duration_seconds || 0) + visibleParts.reduce((sum, part) => sum + part.total_duration_seconds, 0),
        })
        if (!published && !opening) {
          setSceneIdx(0)
          setSceneElapsed(0)
          setRevealAnswer(false)
        }
        published = end
      }
      const failed = await buildSections(saved, load, publish, () => cancelled.current)
      if (cancelled.current) return
      if (failed.size) {
        publish(saved, true)
        const numbers = [...failed.keys()].map(i => i + 1).join(', ')
        setError('Still missing section(s) ' + numbers + '. Retry to fill only these gaps.')
      } else {
        publish(saved, true)
        parts.current = []
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setGenerating(false)
    }
  }

  useEffect(() => {
    if (!visible) setPlaying(false)
  }, [visible])

  useEffect(() => {
    if (!autoTeach) return
    const timer = setTimeout(handleGenerate, 0)
    return () => clearTimeout(timer)
  }, [autoTeach])

  const handleFullscreen = () => {
    if (stageRef.current?.requestFullscreen) {
      stageRef.current.requestFullscreen()
    }
  }

  const handlePrintSlides = () => {
    if (!storyboard) return
    const win = window.open('', '_blank', 'width=960,height=720')
    if (!win) return

    const slidesHtml = scenes
      .map((sc) => {
        let extra = ''
        if (sc.bullets?.length) {
          extra += `<ul>${sc.bullets.map((b) => `<li>${b}</li>`).join('')}</ul>`
        }
        if (sc.items?.length) {
          extra += `<ul>${sc.items
            .map((it) => `<li><strong>${it.term || it.formula}:</strong> ${it.definition || it.explanation}</li>`)
            .join('')}</ul>`
        }
        if (sc.steps?.length) {
          extra += `<p><strong>Flow:</strong> ${sc.steps.map((s) => `${s.label} (${s.detail})`).join(' → ')}</p>`
        }
        if (sc.headers?.length && sc.rows?.length) {
          extra += `<table><thead><tr>${sc.headers.map((h) => `<th>${h}</th>`).join('')}</tr></thead><tbody>${sc.rows
            .map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join('')}</tr>`)
            .join('')}</tbody></table>`
        }
        if (sc.question) {
          extra += `<p><strong>Q:</strong> ${sc.question}<br/><strong>A:</strong> ${sc.answer}</p>`
        }
        return `
          <div class="slide">
            <div class="meta">Scene ${sc.index} • ${sc.scene_type.toUpperCase()}</div>
            <h2>${sc.title}</h2>
            ${sc.subtitle ? `<p class="sub">${sc.subtitle}</p>` : ''}
            ${extra}
            <p class="script"><em>Narration:</em> ${sc.narration}</p>
          </div>
        `
      })
      .join('')

    win.document.write(`
      <!doctype html>
      <html>
        <head>
          <meta charset="utf-8" />
          <title>${storyboard.title} — Revision Slides</title>
          <style>
            body { font-family: 'Segoe UI', Arial, sans-serif; color: #111827; margin: 32px; line-height: 1.5; }
            h1 { color: #065f46; margin-bottom: 4px; }
            .slide { border: 1px solid #d1d5db; border-left: 5px solid #059669; border-radius: 10px; padding: 16px 20px; margin-bottom: 16px; page-break-inside: avoid; }
            .meta { font-size: 11px; color: #047857; font-weight: 700; letter-spacing: 0.05em; }
            .sub { color: #6b7280; margin-top: 0; font-size: 13px; }
            table { width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 12px; }
            th, td { border: 1px solid #d1d5db; padding: 6px 10px; text-align: left; }
            th { background: #ecfdf5; }
            .script { font-size: 12px; color: #374151; background: #f9fafb; padding: 8px 10px; border-radius: 6px; margin-top: 10px; }
            @media print { body { margin: 16px; } }
          </style>
        </head>
        <body>
          <h1>${storyboard.title}</h1>
          <p>${storyboard.subtitle || topic}</p>
          ${slidesHtml}
          <script>window.onload = function() { window.print(); }</script>
        </body>
      </html>
    `)
    win.document.close()
  }

  if (!storyboard) {
    return (
      <div className="glass-card rounded-3xl p-10 text-center">
        <div className="mx-auto mb-4 inline-flex h-16 w-16 items-center justify-center rounded-2xl border border-emerald-400/35 bg-emerald-500/15 text-emerald-300">
          <Sparkles className="h-8 w-8" />
        </div>
        <h3 className="text-2xl font-extrabold text-white">
          Guided revision video
        </h3>
        <p className="mx-auto mt-2 max-w-xl text-sm leading-relaxed text-slate-300">
          Work through your notes one concept at a time. Hear why each idea works,
          follow a worked example, then try a question before the answer appears.
          New PDF uploads include visual reading for scans and diagrams.
          Longer uploads take more time.
        </p>
        <div className="mx-auto mt-5 flex max-w-lg flex-wrap items-center justify-center gap-2 text-[11px] text-emerald-200">
          {['Worked examples', 'Memory cues', 'Practice tasks', 'Recall checks', 'Narration'].map(
            (chip) => (
              <span
                key={chip}
                className="rounded-full border border-emerald-400/30 bg-emerald-500/10 px-3 py-1 font-medium"
              >
                {chip}
              </span>
            )
          )}
        </div>
        {error && <p className="mt-4 text-xs text-rose-300">{error}</p>}
        <button
          onClick={handleGenerate}
          disabled={generating}
          className="neon-btn mt-7 inline-flex items-center gap-2 rounded-2xl px-7 py-3.5 text-sm font-bold text-white disabled:opacity-50"
        >
          {generating ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              {progress}
            </>
          ) : (
            <>
              <Play className="h-4 w-4 fill-current" />
              {error ? 'Retry section' : 'Generate revision video'}
            </>
          )}
        </button>
      </div>
    )
  }

  const SceneIcon = sceneIcon(scene?.scene_type)
  const progressPct = Math.min(100, (sceneElapsed / sceneDuration) * 100)

  return (
    <div className="space-y-5">
      {/* Top Toolbar */}
      <div className="glass-card flex flex-wrap items-center justify-between gap-3 rounded-2xl px-5 py-3.5">
        <div>
          <h3 className="text-base font-bold text-white">{storyboard.title}</h3>
          <p className="text-xs text-slate-300">
            {scenes.length} animated scenes • ~{formatTime(storyboard.total_duration_seconds || 0)} narrated revision
            {storyboard.is_demo && ' • Demo Preview'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={handlePrintSlides}
            className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-400/35 bg-emerald-500/15 px-3.5 py-2 text-xs font-semibold text-emerald-100 hover:bg-emerald-500/25"
          >
            <Printer className="h-3.5 w-3.5" />
            Save Slides PDF
          </button>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-black/30 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-white/10 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${generating ? 'animate-spin' : ''}`} />
            {generating ? progress : error ? "Retry section" : "Regenerate"}
          </button>
        </div>
      </div>

      {error && <p role="alert" className="text-rose-300">{error}</p>}
      <div className="flex flex-wrap gap-3 text-sm text-slate-200">
        {!storyboard.is_demo && (
          <label className="flex min-w-0 flex-1 items-center gap-2">
            Topic
            <select className="min-w-0 flex-1 rounded-xl bg-slate-900 p-2"
              value={scenes.findLastIndex((sc, i) => i <= sceneIdx && sc.scene_type === 'concepts')}
              onChange={e => setSceneIdx(Number(e.target.value))}>
              {scenes.map((sc, i) => sc.scene_type === 'concepts' && (
                <option key={i} value={i}>{sc.title}</option>
              ))}
            </select>
          </label>
        )}
        <label className="flex min-w-0 items-center gap-2">
          Voice
          <select className="rounded-xl bg-slate-900 p-2"
            value={voiceId} onChange={e => setVoiceId(e.target.value)}>
            <option>Kore</option>
            <option>Charon</option>
            <option>Sulafat</option>
          </select>
        </label>
      </div>

      {/* Animated video stage */}
      <div ref={stageRef} className="glass-card overflow-hidden rounded-3xl border border-white/20">
        <div className="relative flex min-h-[420px] flex-col justify-between bg-gradient-to-br from-[#071821]/95 via-[#09202a]/92 to-[#06141a]/95 p-6 sm:p-10">
          {/* Scene Header Pill */}
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-emerald-200">
              <SceneIcon className="h-3.5 w-3.5" />
              {scene?.subtitle || scene?.scene_type?.replace('_', ' ')}
            </span>
            <span className="font-mono text-xs text-slate-300">
              Scene {sceneIdx + 1} / {scenes.length}
            </span>
          </div>

          {/* Animated Scene Body */}
          <div key={scene?.index} className="my-auto animate-fadeIn py-4">
            <h2 className="text-2xl font-extrabold tracking-tight text-white sm:text-4xl">
              {scene?.title}
            </h2>
            {storyboard.is_demo && scene?.subtitle && (
              <p className="mt-1.5 text-sm font-medium text-emerald-300 sm:text-base">
                {scene.subtitle}
              </p>
            )}

            {/* Bullets (title, concepts, exam_tips, recap) */}
            {scene?.bullets && scene.bullets.length > 0 && (
              <ul className="mt-5 grid gap-2.5 sm:grid-cols-2">
                {scene.bullets.map((b, i) => (
                  <li
                    key={i}
                    className="flex items-start gap-2.5 rounded-2xl border border-white/10 bg-black/35 px-4 py-3 text-xs leading-relaxed text-slate-100 sm:text-sm"
                  >
                    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-emerald-500/25 text-[11px] font-bold text-emerald-200">
                      {i + 1}
                    </span>
                    <span>{b}</span>
                  </li>
                ))}
              </ul>
            )}

            {/* Definitions or Formulas */}
            {scene?.items && scene.items.length > 0 && (
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {scene.items.map((it, i) => (
                  <div
                    key={i}
                    className="rounded-2xl border border-emerald-400/25 bg-black/40 p-4"
                  >
                    <p
                      className={`font-bold text-emerald-300 ${
                        scene.scene_type === 'formula' ? 'font-mono text-base' : 'text-sm'
                      }`}
                    >
                      {it.term || it.formula}
                    </p>
                    <p className="mt-1 text-xs leading-relaxed text-slate-200 sm:text-sm">
                      {it.definition || it.explanation}
                    </p>
                  </div>
                ))}
              </div>
            )}

            {/* Diagram Flow */}
            {scene?.steps && scene.steps.length > 0 && (
              <div className="mt-6 flex flex-wrap items-center gap-2.5">
                {scene.steps.map((st, i) => (
                  <React.Fragment key={i}>
                    <div className="min-w-[140px] flex-1 rounded-2xl border border-sky-400/35 bg-sky-950/40 p-4">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-sky-300">
                        Step {i + 1}
                      </p>
                      <p className="mt-1 text-sm font-bold text-white">{st.label}</p>
                      <p className="mt-1 text-xs leading-snug text-slate-200">{st.detail}</p>
                    </div>
                    {i < scene.steps.length - 1 && (
                      <ArrowRight className="hidden h-5 w-5 shrink-0 text-emerald-300 sm:block" />
                    )}
                  </React.Fragment>
                ))}
              </div>
            )}

            {/* Comparison Table */}
            {scene?.headers && scene?.rows && (
              <div className="mt-5 overflow-x-auto rounded-2xl border border-white/15 bg-black/40">
                <table className="min-w-full divide-y divide-white/10 text-left text-xs sm:text-sm">
                  <thead className="bg-emerald-950/65">
                    <tr>
                      {scene.headers.map((h, i) => (
                        <th key={i} className="px-4 py-2.5 font-bold text-emerald-200">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/10">
                    {scene.rows.map((row, rIdx) => (
                      <tr key={rIdx}>
                        {row.map((cell, cIdx) => (
                          <td
                            key={cIdx}
                            className={`px-4 py-2.5 ${
                              cIdx === 0 ? 'font-semibold text-white' : 'text-slate-200'
                            }`}
                          >
                            {cell}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Flashcard Recall Scene */}
            {scene?.scene_type === 'flashcard' && (
              <div
                onClick={() => setRevealAnswer((r) => !r)}
                className="mx-auto mt-6 max-w-2xl cursor-pointer rounded-3xl border border-emerald-400/40 bg-black/45 p-7 text-center transition hover:border-emerald-300"
              >
                <p className="text-[11px] font-bold uppercase tracking-widest text-emerald-300">
                  {revealAnswer ? 'Answer Revealed' : 'Question — Tap to Reveal Answer'}
                </p>
                <p className="mt-3 text-lg font-bold leading-relaxed text-white sm:text-2xl">
                  {revealAnswer ? scene.answer : scene.question}
                </p>
              </div>
            )}
          </div>

          {/* Live Narration Subtitle Bar */}
          <div className="mt-2 rounded-xl border border-white/10 bg-black/65 px-4 py-2.5 text-center text-xs leading-relaxed text-slate-100 backdrop-blur-md sm:text-sm">
            {revealAnswer && scene?.answer ? scene.answer : scene?.narration}
            {audioStatus && <p role="status" className="text-emerald-300">{audioStatus}</p>}
            {audioError && <p role="alert" className="text-rose-300">{audioError} Press Play to retry.</p>}
          </div>
        </div>

        {/* Transport Controls */}
        <div className="space-y-3 border-t border-white/10 bg-black/50 px-5 py-4">
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-teal-300 transition-all duration-200"
              style={{ width: `${progressPct}%` }}
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <button
                onClick={() => setSceneIdx((i) => Math.max(0, i - 1))}
                disabled={sceneIdx === 0}
                className="rounded-xl border border-white/15 bg-black/30 p-2 text-slate-200 hover:bg-white/10 disabled:opacity-35"
              >
                <SkipBack className="h-4 w-4" />
              </button>
              <button
                onClick={() => playing ? setPlaying(false) : play()}
                className="neon-btn inline-flex items-center gap-2 rounded-xl px-5 py-2 text-xs font-bold text-white"
              >
                {playing ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4 fill-current" />}
                {playing ? 'Pause' : 'Play Video'}
              </button>
              <button
                onClick={() => setSceneIdx((i) => Math.min(scenes.length - 1, i + 1))}
                disabled={sceneIdx >= scenes.length - 1}
                className="rounded-xl border border-white/15 bg-black/30 p-2 text-slate-200 hover:bg-white/10 disabled:opacity-35"
              >
                <SkipForward className="h-4 w-4" />
              </button>
              <button
                onClick={() => {
                  setSceneIdx(0)
                  setRestart(i => i + 1)
                  play()
                }}
                className="rounded-xl border border-white/15 bg-black/30 p-2 text-slate-300 hover:bg-white/10"
                title="Restart video"
              >
                <RotateCcw className="h-4 w-4" />
              </button>
              <button
                onClick={() => {
                  if (muted && playing) {
                    context.current ||= new AudioContext()
                    context.current.resume()
                  }
                  setMuted(!muted)
                }}
                className="rounded-xl border border-white/15 bg-black/30 p-2 text-slate-300 hover:bg-white/10"
                title={muted ? 'Unmute narration' : 'Mute narration'}
              >
                {muted ? <VolumeX className="h-4 w-4 text-rose-300" /> : <Volume2 className="h-4 w-4 text-emerald-300" />}
              </button>
            </div>

            <div className="flex items-center gap-2">
              <div className="flex items-center rounded-xl border border-white/15 bg-black/35 p-0.5">
                {SPEEDS.map((s) => (
                  <button
                    key={s}
                    onClick={() => setSpeed(s)}
                    className={`rounded-lg px-2 py-1 text-[11px] font-medium transition ${
                      speed === s ? 'bg-emerald-500/25 text-emerald-200' : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    {s}x
                  </button>
                ))}
              </div>
              <button
                onClick={handleFullscreen}
                className="rounded-xl border border-white/15 bg-black/30 p-2 text-slate-300 hover:bg-white/10"
                title="Fullscreen"
              >
                <Maximize2 className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Scene Timeline Strip */}
      <div className="flex gap-2 overflow-x-auto pb-2">
        {scenes.map((sc, i) => (
          <button
            key={sc.index || i}
            onClick={() => setSceneIdx(i)}
            className={`min-w-[155px] shrink-0 rounded-2xl border p-3 text-left transition ${
              i === sceneIdx
                ? 'border-emerald-400 bg-emerald-500/15 text-white'
                : 'border-white/10 bg-black/30 text-slate-300 hover:border-white/25'
            }`}
          >
            <p className="text-[10px] font-bold uppercase tracking-wider text-emerald-300">
              {i + 1}. {sc.subtitle || sc.scene_type.replace('_', ' ')}
            </p>
            <p className="mt-0.5 line-clamp-1 text-xs font-semibold">{sc.title}</p>
          </button>
        ))}
      </div>
    </div>
  )
}
