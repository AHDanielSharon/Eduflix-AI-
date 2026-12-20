import React from 'react'
import { GraduationCap, Home, Layers, AlertTriangle } from 'lucide-react'

export default function Navbar({
  configStatus,
  onGoHome,
  currentView,
  onOpenRecent,
}) {
  const showDemo = configStatus && !configStatus.live_mode_available

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-[#061018]/55 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-3 px-4 py-3.5 sm:px-6 lg:px-10">
        <button
          onClick={onGoHome}
          className="flex items-center gap-2.5 text-left transition hover:opacity-90"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-emerald-300/30 bg-gradient-to-br from-emerald-600 to-teal-700 shadow-lg">
            <GraduationCap className="h-5 w-5 text-white" />
          </div>
          <span className="text-lg font-bold tracking-tight text-white">
            EDUFLIX <span className="text-emerald-300">AI</span>
          </span>
        </button>

        <div className="flex items-center gap-2.5">
          {showDemo && (
            <div
              title={configStatus.message}
              className="hidden items-center gap-1.5 rounded-full border border-amber-400/35 bg-amber-500/15 px-3 py-1 text-xs font-medium text-amber-200 sm:flex"
            >
              <AlertTriangle className="h-3.5 w-3.5" />
              Demo Mode
            </div>
          )}

          {currentView !== 'home' && (
            <button
              onClick={onGoHome}
              className="flex items-center gap-1.5 rounded-xl border border-white/15 bg-black/30 px-3.5 py-2 text-xs font-medium text-white transition hover:bg-white/15"
            >
              <Home className="h-3.5 w-3.5" />
              Home
            </button>
          )}

          {onOpenRecent && currentView === 'home' && (
            <a
              href="#recent-lessons"
              className="flex items-center gap-1.5 rounded-xl border border-white/15 bg-black/30 px-3.5 py-2 text-xs font-medium text-white transition hover:bg-white/15"
            >
              <Layers className="h-3.5 w-3.5" />
              My Lessons
            </a>
          )}
        </div>
      </div>
    </header>
  )
}
