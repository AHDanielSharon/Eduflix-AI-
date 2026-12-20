import React, { useState } from 'react'
import { X, ShieldCheck } from 'lucide-react'

export default function Footer() {
  const [modal, setModal] = useState(null) // null | 'privacy' | 'terms'

  return (
    <>
      <footer className="mt-16 border-t border-white/10 bg-[#061018]/45 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1440px] flex-col items-center justify-between gap-2 px-4 py-5 text-xs text-slate-300 sm:flex-row sm:px-6 lg:px-10">
          <p>© {new Date().getFullYear()} EDUFLIX AI</p>
          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={() => setModal('privacy')}
              className="transition hover:text-emerald-300"
            >
              Privacy Policy
            </button>
            <button
              type="button"
              onClick={() => setModal('terms')}
              className="transition hover:text-emerald-300"
            >
              Terms of Use
            </button>
          </div>
        </div>
      </footer>

      {modal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="glass-card max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-3xl border border-white/20 p-6">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-emerald-300" />
                <h3 className="text-base font-bold text-white">
                  {modal === 'privacy' ? 'Privacy Policy' : 'Terms of Use'}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setModal(null)}
                className="rounded-lg border border-white/15 bg-black/30 p-1.5 text-slate-300 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {modal === 'privacy' ? (
              <div className="space-y-3 text-xs leading-relaxed text-slate-200">
                <p>
                  <strong>Uploaded Files:</strong> Your PDF, PPTX, DOCX, or TXT files are parsed in memory to extract study topics. Original binary files are not permanently stored on disk.
                </p>
                <p>
                  <strong>Lesson Data:</strong> Extracted topic text, saved bookmarks, flashcards, and AI chat messages are stored in the app database so you can revisit and export them.
                </p>
                <p>
                  <strong>Third-Party APIs:</strong> Topic queries and excerpts are processed via Google Gemini API and YouTube Data API v3 solely to generate your lesson and answers.
                </p>
              </div>
            ) : (
              <div className="space-y-3 text-xs leading-relaxed text-slate-200">
                <p>
                  <strong>Educational Content & Attribution:</strong> Videos are embedded directly through authorized YouTube IFrame playback with full creator attribution. EDUFLIX AI does not download, modify, or redistribute third-party videos.
                </p>
                <p>
                  <strong>AI Accuracy Notice:</strong> AI-generated explanations, timestamps, MCQs, and flashcards are study aids and may contain mistakes. Always verify critical exam facts against your official syllabus and textbook.
                </p>
                <p>
                  <strong>Fair Use:</strong> Automated scraping or abuse of lesson generation endpoints is rate-limited to keep the service fast for students.
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </>
  )
}
