import React, { useEffect, useState } from 'react'
import {
  Layers,
  RotateCw,
  CheckCircle2,
  RotateCcw,
  Trash2,
  Plus,
  Loader2,
  Sparkles,
} from 'lucide-react'
import { api } from '../api/client'

export default function FlashcardsPanel({ lessonId, lessonContext = null }) {
  const [cards, setCards] = useState([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [currentIdx, setCurrentIdx] = useState(0)
  const [flipped, setFlipped] = useState(false)
  const [showAdd, setShowAdd] = useState(false)
  const [front, setFront] = useState('')
  const [back, setBack] = useState('')
  const [filter, setFilter] = useState('all') // all | review | mastered

  const loadCards = async () => {
    setLoading(true)
    try {
      const data = await api.listFlashcards(lessonId)
      setCards(data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadCards()
  }, [lessonId])

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      const data = await api.generateFlashcards(lessonId, lessonContext)
      setCards(data)
      setCurrentIdx(0)
      setFlipped(false)
    } finally {
      setGenerating(false)
    }
  }

  const handleAddCard = async (e) => {
    e.preventDefault()
    if (!front.trim() || !back.trim()) return
    const created = await api.createFlashcard(lessonId, {
      front: front.trim(),
      back: back.trim(),
    })
    setCards((prev) => [...prev, created])
    setFront('')
    setBack('')
    setShowAdd(false)
  }

  const visibleCards = cards.filter((c) => {
    if (filter === 'review') return c.mastery_level < 2
    if (filter === 'mastered') return c.mastery_level >= 2
    return true
  })

  const safeIdx = visibleCards.length ? Math.min(currentIdx, visibleCards.length - 1) : 0
  const activeCard = visibleCards[safeIdx]
  const masteredCount = cards.filter((c) => c.mastery_level >= 2).length
  const reviewCount = cards.length - masteredCount

  const handleReview = async (gotIt) => {
    if (!activeCard) return
    const updated = await api.reviewFlashcard(lessonId, activeCard.id, gotIt)
    setCards((prev) => prev.map((c) => (c.id === updated.id ? updated : c)))
    setFlipped(false)
    if (visibleCards.length > 1) {
      setCurrentIdx((prev) => (prev + 1) % visibleCards.length)
    }
  }

  const handleDelete = async (cardId) => {
    await api.deleteFlashcard(lessonId, cardId)
    setCards((prev) => prev.filter((c) => c.id !== cardId))
    setFlipped(false)
  }

  if (loading) {
    return (
      <div className="glass-card flex items-center justify-center rounded-3xl p-12 text-slate-300">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-emerald-400" />
        Loading flashcards...
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header Toolbar */}
      <div className="glass-card flex flex-wrap items-center justify-between gap-3 rounded-2xl p-4">
        <div>
          <h3 className="text-lg font-bold text-white">Spaced-Repetition Flashcards</h3>
          <p className="text-xs text-slate-300">
            {cards.length} cards • {masteredCount} mastered • {reviewCount} to review
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setShowAdd((s) => !s)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-black/30 px-3.5 py-2 text-xs font-medium text-white hover:bg-white/10"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Card
          </button>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="neon-btn inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
          >
            {generating ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Sparkles className="h-3.5 w-3.5" />
            )}
            {cards.length ? 'Generate More' : 'Generate Flashcards'}
          </button>
        </div>
      </div>

      {showAdd && (
        <form onSubmit={handleAddCard} className="glass-card space-y-3 rounded-2xl p-5">
          <input
            value={front}
            onChange={(e) => setFront(e.target.value)}
            placeholder="Question / Front of card..."
            className="w-full rounded-xl border border-white/15 bg-black/40 px-3.5 py-2.5 text-sm text-white placeholder-slate-400 focus:border-emerald-400/60 focus:outline-none"
          />
          <textarea
            value={back}
            onChange={(e) => setBack(e.target.value)}
            rows={2}
            placeholder="Answer / Back of card..."
            className="w-full rounded-xl border border-white/15 bg-black/40 px-3.5 py-2.5 text-sm text-white placeholder-slate-400 focus:border-emerald-400/60 focus:outline-none"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowAdd(false)}
              className="rounded-xl border border-white/15 px-4 py-2 text-xs text-slate-300"
            >
              Cancel
            </button>
            <button type="submit" className="neon-btn rounded-xl px-5 py-2 text-xs font-semibold text-white">
              Save Card
            </button>
          </div>
        </form>
      )}

      {cards.length === 0 ? (
        <div className="glass-card rounded-3xl p-12 text-center">
          <div className="mx-auto mb-3 inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/15 text-emerald-300">
            <Layers className="h-7 w-7" />
          </div>
          <h4 className="text-lg font-bold text-white">No flashcards yet</h4>
          <p className="mx-auto mt-1 max-w-md text-xs text-slate-300">
            Click “Generate Flashcards” to build active-recall cards from this lesson, or save any AI Tutor answer straight into your deck.
          </p>
        </div>
      ) : (
        <>
          {/* Filter Chips */}
          <div className="flex flex-wrap gap-2">
            {[
              ['all', `All (${cards.length})`],
              ['review', `To Review (${reviewCount})`],
              ['mastered', `Mastered (${masteredCount})`],
            ].map(([key, label]) => (
              <button
                key={key}
                onClick={() => {
                  setFilter(key)
                  setCurrentIdx(0)
                  setFlipped(false)
                }}
                className={`rounded-full border px-3.5 py-1 text-xs font-semibold transition ${
                  filter === key
                    ? 'border-emerald-400 bg-emerald-500/20 text-white'
                    : 'border-white/15 bg-black/30 text-slate-300 hover:text-white'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {activeCard ? (
            <div className="mx-auto max-w-2xl space-y-4">
              <div
                onClick={() => setFlipped((f) => !f)}
                className="glass-card flex min-h-[260px] cursor-pointer flex-col justify-between rounded-3xl border border-white/20 p-8 text-center transition hover:border-emerald-400/50"
              >
                <div className="flex items-center justify-between text-[11px] text-slate-300">
                  <span>
                    Card {safeIdx + 1} of {visibleCards.length}
                  </span>
                  <span className="rounded-full border border-emerald-400/30 bg-emerald-500/15 px-2.5 py-0.5 text-[10px] font-semibold uppercase text-emerald-200">
                    {activeCard.mastery_level >= 2 ? 'Mastered' : flipped ? 'Answer' : 'Question'}
                  </span>
                </div>

                <div className="my-6">
                  <p className="text-lg font-bold leading-relaxed text-white sm:text-xl">
                    {flipped ? activeCard.back : activeCard.front}
                  </p>
                </div>

                <div className="flex items-center justify-center gap-1.5 text-xs text-slate-400">
                  <RotateCw className="h-3.5 w-3.5" />
                  Click card to {flipped ? 'see question' : 'reveal answer'}
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <button
                  onClick={() => handleReview(false)}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl border border-amber-400/35 bg-amber-500/15 px-4 py-3 text-sm font-semibold text-amber-200 transition hover:bg-amber-500/25"
                >
                  <RotateCcw className="h-4 w-4" />
                  Review Again
                </button>
                <button
                  onClick={() => handleReview(true)}
                  className="neon-btn inline-flex flex-1 items-center justify-center gap-2 rounded-xl px-4 py-3 text-sm font-semibold text-white"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  Got It
                </button>
                <button
                  onClick={() => handleDelete(activeCard.id)}
                  className="rounded-xl border border-white/15 bg-black/30 p-3 text-slate-400 transition hover:border-rose-400/40 hover:text-rose-300"
                  title="Delete card"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ) : (
            <p className="py-8 text-center text-sm text-slate-300">
              No cards in this filter yet.
            </p>
          )}
        </>
      )}
    </div>
  )
}
