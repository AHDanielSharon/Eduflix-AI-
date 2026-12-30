import { previewTopics } from './previewTopics'
import { prepareNotes } from './readNotes'
const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '') + '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const data = await res.json()
      detail = data.detail || data.message || detail
    } catch {
      // ignore json parse failure
    }
    throw Object.assign(new Error(detail), { status: res.status })
  }
  return res.json()
}

async function upload(path, body) {
  for (let attempt = 0; attempt < 2; attempt++) {
    let response
    try {
      response = await fetch(API_BASE + path, { method: 'POST', body })
    } catch {
      if (!attempt) continue
      throw new Error('The upload connection was interrupted. Check your connection and retry.')
    }
    const data = await response.json().catch(() => null)
    if (response.ok && data) return data
    if (!attempt && [502, 503, 504].includes(response.status)) continue
    const error = new Error(data?.detail || 'Upload failed (' + response.status + '). Please retry.')
    error.status = response.status
    throw error
  }
}

export const api = {
  getConfigStatus: () => request('/config/status'),
  analyseTopic: (topic, useDemo = false) =>
    request('/topics/analyse', {
      method: 'POST',
      body: JSON.stringify({ topic, use_demo: useDemo }),
    }),
  generateLesson: (topic, mode = 'auto', language = 'en') =>
    request('/lessons/generate', {
      method: 'POST',
      body: JSON.stringify({ topic, mode, language }),
    }),
  generateFromNotes: async (input, language = 'en', update = () => {}, preview = () => {}, session = {}) => {
    const read = async (images, diagramsOnly) => {
      const body = new FormData()
      if (diagramsOnly) body.append('diagrams_only', 'true')
      images.forEach(image => body.append('files', image, 'page.jpg'))
      return upload('/notes/read-images', body)
    }
    const searches = session.searches ||= new Map()
    const showPreviews = pages => {
      const topics = previewTopics(pages)
      const publish = () => {
        const seen = new Set()
        const cards = []
        for (const { subject, page, results } of [...searches.values()].sort((a,b) => a.page - b.page)) {
          for (const result of results) {
            if (seen.has(result.id)) continue
            seen.add(result.id)
            cards.push({ ...result, subject, page })
            if (searches.size > 1) break
          }
        }
        preview(cards)
      }
      for (const { title: subject, page, key } of topics) {
        if (searches.has(key) || searches.size >= 8) continue
        const entry = { subject, page, results: [] }
        searches.set(key, entry)
        request('/notes/first-videos?' + new URLSearchParams({ subject, language }))
          .then(results => { entry.results = results; publish() }).catch(() => {})
      }
    }
    const file = session.prepared ||= await prepareNotes(input, read, update, showPreviews, session)

    if (file.size > 4000000) throw new Error('The extracted document exceeds 4 MB. Split it into smaller chapters.')
    update('Identifying topics and finding YouTube videos...', 60)
    const body = new FormData()
    body.append('file', file)
    body.append('language', language)
    // Start the first teaching section while YouTube discovery runs.
    let firstSection
    if (/\.(txt|md)$/i.test(file.name)) {
      const source = (await file.text()).trim()
      if (source) {
        if (!searches.size) showPreviews([source])
        firstSection = session.firstSection ||= api.generateRevisionVideo('pending-notes', {
          topic: file.name.replace(/\.[^.]+$/, ''), source_notes_text: source,
        }, 0).catch(() => { session.firstSection = null; return null })
      }
    }
    const job = await upload('/lessons/generate-from-notes', body)
    return { ...job, firstSection }
  },
  getJob: (jobId) => request(`/jobs/${jobId}`),
  listLessons: () => request('/lessons'),
  getLesson: (lessonId) => request(`/lessons/${lessonId}`),
  deleteLesson: (lessonId) =>
    request(`/lessons/${lessonId}`, { method: 'DELETE' }),
  getChat: (lessonId) => request(`/lessons/${lessonId}/chat`),
  askTutor: (lessonId, payload) =>
    request(`/lessons/${lessonId}/ask`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getNotes: (lessonId) => request(`/lessons/${lessonId}/notes`),
  generateNotes: (lessonId) =>
    request(`/lessons/${lessonId}/notes/generate`, { method: 'POST' }),
  getQuiz: (lessonId) => request(`/lessons/${lessonId}/quiz`),
  generateQuiz: (lessonId, fallback = null) =>
    request(`/lessons/${lessonId}/quiz/generate`, {
      method: 'POST',
      body: JSON.stringify(fallback || {}),
    }),
  swapSegmentVideo: (lessonId, segmentId, videoId = null) =>
    request(`/lessons/${lessonId}/segments/${segmentId}/swap`, {
      method: 'POST',
      body: JSON.stringify({ video_id: videoId }),
    }),
  listBookmarks: (lessonId) => request(`/lessons/${lessonId}/bookmarks`),
  createBookmark: (lessonId, payload) =>
    request(`/lessons/${lessonId}/bookmarks`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteBookmark: (lessonId, bookmarkId) =>
    request(`/lessons/${lessonId}/bookmarks/${bookmarkId}`, { method: 'DELETE' }),
  listFlashcards: (lessonId) => request(`/lessons/${lessonId}/flashcards`),
  createFlashcard: (lessonId, payload) =>
    request(`/lessons/${lessonId}/flashcards`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  generateFlashcards: (lessonId, fallback = null) =>
    request(`/lessons/${lessonId}/flashcards/generate`, {
      method: 'POST',
      body: JSON.stringify(fallback || {}),
    }),
  reviewFlashcard: (lessonId, cardId, gotIt) =>
    request(`/lessons/${lessonId}/flashcards/${cardId}/review`, {
      method: 'POST',
      body: JSON.stringify({ got_it: gotIt }),
    }),
  deleteFlashcard: (lessonId, cardId) =>
    request(`/lessons/${lessonId}/flashcards/${cardId}`, { method: 'DELETE' }),
  async narrate(text, voice) {
    const response = await fetch(API_BASE + '/revision-video/narrate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, voice }),
    })
    if (!response.ok) {
      const body = await response.json().catch(() => ({}))
      throw new Error(typeof body.detail === 'string' ? body.detail : 'Voice generation failed. Please retry.')
    }
    return response.arrayBuffer()
  },
  generateRevisionVideo: (lessonId, fallback = null, section = 0) =>
    request(`/lessons/${lessonId}/revision-video/generate?section=${section}`, {
      method: 'POST',
      body: JSON.stringify(fallback || {}),
    }),
}
