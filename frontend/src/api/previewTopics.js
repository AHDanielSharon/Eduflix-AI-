// Choose headings from across the source, excluding repeated page furniture.
export function previewTopics(pages) {
  const seen = new Map()
  const groups = Array.from(pages, (text, page) => {
    const lines = (text || '').split(/\n/).map(s => s.trim().replace(/\s+/g, ' '))
    const candidates = []
    for (const raw of lines) {
      const title = raw.replace(/^[\d.()\s]+/, '').replace(/[:?]+$/, '').trim()
      if (title.length < 6 || title.length > 90 || !/\p{L}/u.test(title)) continue
      if (/^(\[?page|module|chapter|unit|lecture|introduction|contents|overview|example|summary|references|appendices)\b(?:\s*[\dIVX]+)?\]?$/i.test(title)) continue
      if (/https?:|@|[=;.!]|^\W*\d{5}|^[A-Z]+\d+[A-Z\d]+$/.test(title)) continue
      const words = title.split(' ')
      if (words.length > 10 || words.length < 2 || !/^[\p{Lu}\p{Lo}]/u.test(title)) continue
      const key = title.toLowerCase()
      const score = (title === title.toUpperCase() ? 5 : 0) +
        (words.filter(w => /^[A-Z]/.test(w)).length >= 2 ? 3 : 0) +
        (/[?:]$/.test(raw) ? 2 : 0) + (words.length <= 6 ? 1 : 0)
      if (score < 2 && words.length > 6) continue
      if (!seen.has(key)) seen.set(key, new Set())
      seen.get(key).add(page)
      candidates.push({ title, page: page + 1, key, score })
    }
    return candidates
  })
  const picked = []
  const used = new Set()
  const slots = Math.min(8, Math.ceil(pages.length / 4))
  for (let i = 0; i < slots; i++) {
    const range = groups.slice(Math.floor(i * pages.length / slots), Math.floor((i + 1) * pages.length / slots))
    const best = range.flat().filter(c => !used.has(c.key) && seen.get(c.key).size <= Math.max(1, pages.length / 4))
      .sort((a, b) => b.score - a.score)[0]
    if (best) {
      picked.push(best)
      used.add(best.key)
    }
  }
  return picked
}
