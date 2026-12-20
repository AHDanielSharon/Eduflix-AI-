export function formatTime(seconds) {
  const safe = Math.max(0, Math.floor(seconds || 0))
  const h = Math.floor(safe / 3600)
  const m = Math.floor((safe % 3600) / 60)
  const s = safe % 60
  if (h > 0) {
    return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  }
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

export function formatDurationLabel(seconds) {
  const safe = Math.max(0, Math.floor(seconds || 0))
  if (safe < 60) return `${safe}s`
  const h = Math.floor(safe / 3600)
  const m = Math.floor((safe % 3600) / 60)
  if (h > 0) return `${h}h ${m}m`
  return `${m} min`
}

export function downloadTextFile(filename, content) {
  const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

export const VIDEO_LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'Hindi' },
  { code: 'ta', label: 'Tamil' },
  { code: 'kn', label: 'Kannada' },
  { code: 'te', label: 'Telugu' },
  { code: 'ml', label: 'Malayalam' },
]

export function getLanguageLabel(code) {
  const match = VIDEO_LANGUAGES.find((l) => l.code === (code || 'en').toLowerCase())
  return match ? match.label : 'English'
}

export function difficultyBadgeStyle(difficulty) {
  switch ((difficulty || '').toLowerCase()) {
    case 'beginner':
      return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
    case 'intermediate':
      return 'bg-sky-500/15 text-sky-300 border-sky-500/30'
    case 'advanced':
      return 'bg-purple-500/15 text-purple-300 border-purple-500/30'
    default:
      return 'bg-slate-500/15 text-slate-300 border-slate-500/30'
  }
}
