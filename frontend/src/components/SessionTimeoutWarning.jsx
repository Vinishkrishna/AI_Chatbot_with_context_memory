import { useState, useEffect } from 'react'

/**
 * Session timeout warning modal
 * Shows when session is about to expire with option to extend
 */
export default function SessionTimeoutWarning({ isOpen, onExtend, onLogout, countdown = 120 }) {
  const [timeLeft, setTimeLeft] = useState(countdown)

  useEffect(() => {
    if (!isOpen) {
      setTimeLeft(countdown)
      return
    }

    const timer = setInterval(() => {
      setTimeLeft(prev => {
        if (prev <= 1) {
          clearInterval(timer)
          onLogout?.()
          return 0
        }
        return prev - 1
      })
    }, 1000)

    return () => clearInterval(timer)
  }, [isOpen, countdown, onLogout])

  if (!isOpen) return null

  const minutes = Math.floor(timeLeft / 60)
  const seconds = timeLeft % 60

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 backdrop-blur-sm">
      <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 max-w-md w-full mx-4 shadow-2xl">
        {/* Warning Icon */}
        <div className="flex justify-center mb-4">
          <div className="w-16 h-16 bg-amber-500/20 rounded-full flex items-center justify-center">
            <svg 
              className="w-8 h-8 text-amber-500" 
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" 
              />
            </svg>
          </div>
        </div>

        {/* Title */}
        <h2 className="text-xl font-semibold text-white text-center mb-2">
          Session Expiring Soon
        </h2>

        {/* Message */}
        <p className="text-slate-400 text-center mb-4">
          Your session will expire due to inactivity. Would you like to stay logged in?
        </p>

        {/* Countdown */}
        <div className="flex justify-center mb-6">
          <div className="bg-slate-900 rounded-lg px-6 py-3 border border-slate-700">
            <span className="text-2xl font-mono font-bold text-amber-500">
              {String(minutes).padStart(2, '0')}:{String(seconds).padStart(2, '0')}
            </span>
          </div>
        </div>

        {/* Progress bar */}
        <div className="h-1 bg-slate-700 rounded-full mb-6 overflow-hidden">
          <div 
            className="h-full bg-amber-500 transition-all duration-1000 ease-linear"
            style={{ width: `${(timeLeft / countdown) * 100}%` }}
          />
        </div>

        {/* Buttons */}
        <div className="flex gap-3">
          <button
            onClick={onLogout}
            className="flex-1 px-4 py-2.5 bg-slate-700 hover:bg-slate-600 text-white rounded-lg font-medium transition-colors"
          >
            Logout Now
          </button>
          <button
            onClick={onExtend}
            className="flex-1 px-4 py-2.5 bg-blue-600 hover:bg-blue-500 text-white rounded-lg font-medium transition-colors"
          >
            Stay Logged In
          </button>
        </div>
      </div>
    </div>
  )
}
