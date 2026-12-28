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
    throw new Error(detail)
  }
  return res.json()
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
  generateFromNotes: async (file, language = 'en') => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('language', language)
    const res = await fetch(`${API_BASE}/lessons/generate-from-notes`, {
      method: 'POST',
      body: formData,
    })
    if (!res.ok) {
      let detail = `Upload failed (${res.status})`
      try {
        const data = await res.json()
        detail = data.detail || data.message || detail
      } catch {
        // ignore
      }
      throw new Error(detail)
    }
    return res.json()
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
