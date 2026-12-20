import React, { useEffect, useRef, useState } from 'react'
import {
  Bot,
  Send,
  User,
  Loader2,
  Sparkles,
  Printer,
  Mic,
  MicOff,
  BookmarkPlus,
  Check,
  Play,
} from 'lucide-react'
import { api } from '../api/client'
import { formatTime } from '../utils/format'

const QUICK_PROMPTS = [
  { label: 'Explain simply', action: 'simple', text: 'Explain this video in simple words.' },
  { label: 'Explain entire video', action: 'entire', text: 'Explain everything covered in this entire video in detail with timestamps.' },
  { label: 'Real-world example', action: 'example', text: 'Give a real-world example.' },
  { label: 'Exam points', action: 'exam', text: 'Give important exam points for this chapter.' },
  { label: 'Recap previous', action: 'previous', text: 'Explain the previous video again.' },
  { label: 'Ask 5 MCQs', action: 'mcq', text: 'Ask five MCQs to test my understanding.' },
]

function parseTimestampToSeconds(mmss) {
  const parts = String(mmss).split(':').map((n) => Number(n))
  if (parts.length === 2 && !Number.isNaN(parts[0]) && !Number.isNaN(parts[1])) {
    return parts[0] * 60 + parts[1]
  }
  if (parts.length === 3 && !Number.isNaN(parts[0]) && !Number.isNaN(parts[1]) && !Number.isNaN(parts[2])) {
    return parts[0] * 3600 + parts[1] * 60 + parts[2]
  }
  return null
}

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function markdownToPrintableHtml(text) {
  const escaped = escapeHtml(cleanRawSymbols(text))
  const formatted = escaped
    .replace(/^### (.+)$/gm, '<h4>$1</h4>')
    .replace(/^## (.+)$/gm, '<h3>$1</h3>')
    .replace(/^# (.+)$/gm, '<h2>$1</h2>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/^- (.+)$/gm, '<li>$1</li>')
    .replace(/^\d+\.\s(.+)$/gm, '<li>$1</li>')
  return formatted.replace(/(<li>.*<\/li>\n?)+/g, (m) => `<ul>${m}</ul>`).replace(/\n/g, '<br/>')
}

function cleanRawSymbols(str) {
  return String(str || '')
    .replace(/\$\$/g, '')
    .replace(/\\\(|\\\)|\\\[|\\\]/g, '')
    .replace(/\\rightarrow|\\to/g, '→')
    .replace(/\\Rightarrow/g, '⇒')
    .replace(/\\times/g, '×')
    .replace(/\\cdot/g, '·')
    .replace(/\\leq/g, '≤')
    .replace(/\\geq/g, '≥')
    .replace(/\\neq/g, '≠')
    .replace(/\\approx/g, '≈')
    .replace(/\$([^$\n]*[A-Za-z_^{}\\]+[^$\n]*)\$/g, '$1')
}

function renderFormattedText(text, onJumpToTimestamp) {
  if (!text) return null
  const lines = cleanRawSymbols(text).split('\n')
  return lines.map((line, lineIdx) => {
    const isHeading = /^#{1,3}\s+/.test(line)
    const isBullet = /^\s*[-*•]\s+/.test(line)
    let cleanLine = isHeading ? line.replace(/^#{1,3}\s+/, '') : line
    if (isBullet) cleanLine = cleanLine.replace(/^\s*[-*•]\s+/, '')

    // Parse **bold**, `code`, [V3 04:12], [Video 3 04:12], and [02:14]
    const parts = cleanLine.split(
      /(\*\*[^*]+\*\*|`[^`]+`|\[(?:V|Video\s*)\d+\s*[-·:,]?\s*\d{1,2}:\d{2}(?::\d{2})?\]|\[\d{1,2}:\d{2}(?::\d{2})?\])/gi
    )
    const rendered = parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return (
          <strong key={i} className="font-semibold text-white">
            {part.slice(2, -2)}
          </strong>
        )
      }
      if (part.startsWith('`') && part.endsWith('`')) {
        return (
          <code key={i} className="rounded bg-black/45 px-1 py-0.5 font-mono text-[11px] text-emerald-200">
            {part.slice(1, -1)}
          </code>
        )
      }
      const crossMatch = part.match(/^\[(?:V|Video\s*)(\d+)\s*[-·:,]?\s*(\d{1,2}:\d{2}(?::\d{2})?)\]$/i)
      if (crossMatch && onJumpToTimestamp) {
        const vNum = parseInt(crossMatch[1], 10)
        const tsStr = crossMatch[2]
        const sec = parseTimestampToSeconds(tsStr)
        if (sec !== null && vNum >= 1) {
          return (
            <button
              key={i}
              type="button"
              onClick={() => onJumpToTimestamp(sec, vNum - 1)}
              className="mx-0.5 inline-flex items-center gap-1 rounded-md border border-emerald-400/50 bg-emerald-500/20 px-1.5 py-0.5 font-mono text-[10px] font-bold text-emerald-200 transition hover:bg-emerald-500/35"
              title={`Jump to Video ${vNum} at ${tsStr}`}
            >
              <Play className="h-2.5 w-2.5 fill-current" />
              Video {vNum} · {tsStr}
            </button>
          )
        }
      }
      if (/^\[\d{1,2}:\d{2}(?::\d{2})?\]$/.test(part) && onJumpToTimestamp) {
        const inner = part.slice(1, -1)
        const sec = parseTimestampToSeconds(inner)
        if (sec !== null) {
          return (
            <button
              key={i}
              type="button"
              onClick={() => onJumpToTimestamp(sec, null)}
              className="mx-0.5 inline-flex items-center gap-0.5 rounded-md border border-emerald-400/40 bg-emerald-500/20 px-1.5 py-0.5 font-mono text-[10px] font-bold text-emerald-200 transition hover:bg-emerald-500/35"
              title={`Jump video to ${inner}`}
            >
              <Play className="h-2.5 w-2.5 fill-current" />
              {inner}
            </button>
          )
        }
      }
      return <React.Fragment key={i}>{part}</React.Fragment>
    })

    if (isHeading) {
      return (
        <div key={lineIdx} className="mt-2 mb-1 text-[13px] font-bold text-emerald-300">
          {rendered}
        </div>
      )
    }
    if (isBullet) {
      return (
        <div key={lineIdx} className="my-0.5 flex items-start gap-2">
          <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400" />
          <span className="flex-1">{rendered}</span>
        </div>
      )
    }
    return (
      <div key={lineIdx} className={cleanLine.trim() === '' ? 'h-2' : ''}>
        {rendered}
      </div>
    )
  })
}

export default function AiTutorPanel({
  lessonId,
  lessonTitle = 'Lesson',
  lessonContext = null,
  activeChapterIndex,
  activeChapterTitle,
  isDemo,
  bookmarks = [],
  onJumpToTimestamp,
  onSaveFlashcard,
}) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [initialLoading, setInitialLoading] = useState(true)
  const [listening, setListening] = useState(false)
  const [savedCardIds, setSavedCardIds] = useState({})
  const endRef = useRef(null)
  const recognitionRef = useRef(null)

  useEffect(() => {
    let active = true
    setInitialLoading(true)
    api
      .getChat(lessonId)
      .then((data) => {
        if (active) setMessages(data)
      })
      .catch(() => {})
      .finally(() => {
        if (active) setInitialLoading(false)
      })
    return () => {
      active = false
      recognitionRef.current?.stop?.()
    }
  }, [lessonId])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const toggleVoiceInput = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRec) {
      alert('Voice input is not supported in this browser. Try Chrome or Edge.')
      return
    }
    if (listening) {
      recognitionRef.current?.stop?.()
      setListening(false)
      return
    }
    const rec = new SpeechRec()
    rec.lang = 'en-IN'
    rec.interimResults = false
    rec.maxAlternatives = 1
    rec.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || ''
      if (transcript) {
        setInput((prev) => (prev ? `${prev} ${transcript}` : transcript))
      }
      setListening(false)
    }
    rec.onerror = () => setListening(false)
    rec.onend = () => setListening(false)
    recognitionRef.current = rec
    rec.start()
    setListening(true)
  }

  const sendMessage = async (text, quickAction = null) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return

    const optimisticUser = {
      id: `tmp-${Date.now()}`,
      role: 'user',
      content: trimmed,
    }
    setMessages((prev) => [...prev, optimisticUser])
    setInput('')
    setLoading(true)

    try {
      const reply = await api.askTutor(lessonId, {
        question: trimmed,
        chapter_index: activeChapterIndex,
        quick_action: quickAction,
        fallback_context: lessonContext
          ? {
              ...lessonContext,
              chat_history: messages
                .slice(-6)
                .filter((m) => !String(m.id).startsWith('err-'))
                .map((m) => ({ role: m.role, content: String(m.content || '').slice(0, 500) })),
            }
          : null,
      })
      setMessages((prev) => [...prev, reply])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `Sorry, I couldn't respond right now: ${err.message}`,
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleSaveAsFlashcard = async (msg, idx) => {
    if (!onSaveFlashcard) return
    // Pair with preceding user question as the flashcard front
    const prevUser = [...messages.slice(0, idx)].reverse().find((m) => m.role === 'user')
    const front = prevUser ? prevUser.content : activeChapterTitle || lessonTitle
    const back = String(msg.content || '').replace(/\*\*/g, '').slice(0, 600)
    await onSaveFlashcard({
      front,
      back,
      chapter: msg.chapter_context || activeChapterTitle || '',
    })
    setSavedCardIds((prev) => ({ ...prev, [msg.id]: true }))
  }

  const handlePrintPdf = () => {
    if (messages.length === 0 && bookmarks.length === 0) return
    const printWin = window.open('', '_blank', 'width=900,height=700')
    if (!printWin) return

    const bookmarksHtml =
      bookmarks.length > 0
        ? `
          <div class="bm-box">
            <h2>Saved Video Bookmarks</h2>
            <ul>
              ${bookmarks
                .map(
                  (b) =>
                    `<li><strong>[${formatTime(b.timestamp_seconds)}]</strong> ${escapeHtml(
                      b.chapter_title
                    )}${b.note ? ` — ${escapeHtml(b.note)}` : ''}</li>`
                )
                .join('')}
            </ul>
          </div>
        `
        : ''

    const bodyHtml = messages
      .map((m) => {
        const isUser = m.role === 'user'
        const ctx = m.chapter_context ? `<div class="ctx">${escapeHtml(m.chapter_context)}</div>` : ''
        return `
          <div class="msg ${isUser ? 'user' : 'assistant'}">
            <div class="role">${isUser ? 'Student Question' : 'EDUFLIX AI Explanation'}</div>
            ${!isUser ? ctx : ''}
            <div class="content">${isUser ? escapeHtml(m.content) : markdownToPrintableHtml(m.content)}</div>
          </div>
        `
      })
      .join('')

    printWin.document.write(`
      <!doctype html>
      <html>
        <head>
          <meta charset="utf-8" />
          <title>${escapeHtml(lessonTitle)} — Study Notes & Doubts</title>
          <style>
            body { font-family: 'Segoe UI', Arial, sans-serif; color: #111827; margin: 36px; line-height: 1.55; }
            h1 { font-size: 22px; margin: 0 0 4px 0; color: #065f46; }
            .meta { font-size: 12px; color: #6b7280; margin-bottom: 24px; border-bottom: 2px solid #10b981; padding-bottom: 10px; }
            .bm-box { margin-bottom: 20px; padding: 14px 16px; background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 10px; }
            .bm-box h2 { font-size: 14px; color: #065f46; margin: 0 0 8px 0; }
            .msg { margin-bottom: 16px; padding: 14px 16px; border-radius: 10px; page-break-inside: avoid; }
            .user { background: #ecfdf5; border-left: 4px solid #059669; }
            .assistant { background: #f9fafb; border: 1px solid #e5e7eb; }
            .role { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #047857; margin-bottom: 4px; }
            .ctx { font-size: 11px; color: #6b7280; margin-bottom: 8px; font-style: italic; }
            .content { font-size: 13px; }
            h2, h3, h4 { color: #065f46; margin: 10px 0 4px 0; }
            ul { margin: 6px 0 6px 18px; padding: 0; }
            li { margin-bottom: 3px; }
            code { background: #f3f4f6; padding: 1px 4px; border-radius: 4px; font-family: Consolas, monospace; font-size: 12px; }
            @media print { body { margin: 18px; } }
          </style>
        </head>
        <body>
          <h1>${escapeHtml(lessonTitle)}</h1>
          <div class="meta">EDUFLIX AI — Saved Doubts, Explanations & Bookmarks • ${new Date().toLocaleString()}</div>
          ${bookmarksHtml}
          ${bodyHtml}
          <script>window.onload = function() { window.print(); }</script>
        </body>
      </html>
    `)
    printWin.document.close()
  }

  return (
    <div className="glass-card flex h-[600px] flex-col overflow-hidden rounded-3xl border border-white/15">
      <div className="border-b border-white/10 bg-black/35 px-4 py-3.5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-600 to-teal-700">
              <Bot className="h-4 w-4 text-white" />
            </div>
            <div className="min-w-0">
              <h3 className="text-sm font-bold text-white">AI Teaching Assistant</h3>
              <p className="truncate text-[11px] text-slate-300">
                {activeChapterTitle || 'Full Lesson'}
              </p>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            {isDemo && (
              <span className="rounded-full border border-amber-400/35 bg-amber-500/15 px-2 py-0.5 text-[10px] font-medium text-amber-200">
                Demo
              </span>
            )}
            <button
              type="button"
              onClick={handlePrintPdf}
              disabled={messages.length === 0 && bookmarks.length === 0}
              title="Print / Save chat & bookmarks as PDF"
              className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-black/35 px-2.5 py-1.5 text-[11px] font-medium text-slate-200 transition hover:border-emerald-400/50 hover:text-emerald-200 disabled:opacity-35"
            >
              <Printer className="h-3.5 w-3.5" />
              PDF
            </button>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {initialLoading ? (
          <div className="flex h-full items-center justify-center text-slate-300">
            <Loader2 className="h-5 w-5 animate-spin text-emerald-400" />
          </div>
        ) : messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center px-3 text-center">
            <div className="mb-3 rounded-2xl bg-emerald-500/15 p-3 text-emerald-300">
              <Sparkles className="h-6 w-6" />
            </div>
            <p className="text-sm font-semibold text-white">
              Ask about any video or concept
            </p>
            <p className="mt-1 text-xs text-slate-300">
              Ask by voice or text — e.g. “Where does he explain this in the 3rd video?” Click any timestamp chip to jump straight there.
            </p>
          </div>
        ) : (
          messages.map((m, idx) => (
            <div
              key={m.id}
              className={`flex gap-2.5 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {m.role !== 'user' && (
                <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-emerald-500/20 text-emerald-300">
                  <Bot className="h-3.5 w-3.5" />
                </div>
              )}
              <div className="max-w-[88%] space-y-1">
                <div
                  className={`rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                    m.role === 'user'
                      ? 'bg-gradient-to-br from-emerald-600 to-teal-700 text-white'
                      : 'border border-white/10 bg-black/40 text-slate-100'
                  }`}
                >
                  {m.role === 'user'
                    ? m.content
                    : renderFormattedText(m.content, onJumpToTimestamp)}
                </div>
                {m.role !== 'user' && onSaveFlashcard && !String(m.id).startsWith('err-') && (
                  <button
                    type="button"
                    disabled={!!savedCardIds[m.id]}
                    onClick={() => handleSaveAsFlashcard(m, idx)}
                    className="ml-1 inline-flex items-center gap-1 text-[10px] font-medium text-slate-400 transition hover:text-emerald-300 disabled:text-emerald-300"
                  >
                    {savedCardIds[m.id] ? (
                      <>
                        <Check className="h-3 w-3" /> Saved to Flashcards
                      </>
                    ) : (
                      <>
                        <BookmarkPlus className="h-3 w-3" /> Save to Flashcards
                      </>
                    )}
                  </button>
                )}
              </div>
              {m.role === 'user' && (
                <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-teal-500/20 text-teal-200">
                  <User className="h-3.5 w-3.5" />
                </div>
              )}
            </div>
          ))
        )}

        {loading && (
          <div className="flex items-center gap-2 text-xs text-slate-300">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-emerald-400" />
            Reading transcript & preparing explanation...
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Quick Prompts */}
      <div className="flex gap-1.5 overflow-x-auto border-t border-white/10 bg-black/25 px-3 py-2">
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q.label}
            onClick={() => sendMessage(q.text, q.action)}
            disabled={loading}
            className="shrink-0 rounded-full border border-white/15 bg-black/35 px-2.5 py-1 text-[11px] font-medium text-slate-200 transition hover:border-emerald-400/50 hover:text-emerald-200 disabled:opacity-40"
          >
            {q.label}
          </button>
        ))}
      </div>

      {/* Input with Voice Mic Button */}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          sendMessage(input)
        }}
        className="flex items-center gap-2 border-t border-white/10 bg-black/35 p-3"
      >
        <button
          type="button"
          onClick={toggleVoiceInput}
          title={listening ? 'Stop voice input' : 'Ask doubt with voice'}
          className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border transition ${
            listening
              ? 'border-rose-400 bg-rose-500/25 text-rose-200 animate-pulse'
              : 'border-white/15 bg-black/45 text-slate-300 hover:border-emerald-400/50 hover:text-emerald-200'
          }`}
        >
          {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
        </button>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={listening ? 'Listening...' : 'Ask about any video or doubt...'}
          className="flex-1 rounded-xl border border-white/15 bg-black/45 px-3.5 py-2 text-xs text-white placeholder-slate-400 focus:border-emerald-400/60 focus:outline-none"
        />
        <button
          type="submit"
          disabled={!input.trim() || loading}
          className="neon-btn flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-white disabled:opacity-40"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  )
}
