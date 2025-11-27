import { useNavigate, useParams } from 'react-router-dom'
import { useChatStore } from '../../store/chatStore'
import { useAuthStore } from '../../store/authStore'
import { format } from 'date-fns'
import {
  Brain,
  Plus,
  MessageSquare,
  FileSpreadsheet,
  Lightbulb,
  FileText,
  Rocket,
  Trash2,
  LogOut,
  User,
} from 'lucide-react'
import clsx from 'clsx'
import ResizeHandle from './ResizeHandle'

// Icon mapping for different conversation types
const getSessionIcon = (title) => {
  const lowerTitle = title.toLowerCase()
  if (lowerTitle.includes('project') || lowerTitle.includes('planning')) {
    return MessageSquare
  }
  if (lowerTitle.includes('budget') || lowerTitle.includes('analysis')) {
    return FileSpreadsheet
  }
  if (lowerTitle.includes('marketing') || lowerTitle.includes('strategy')) {
    return Lightbulb
  }
  if (lowerTitle.includes('code') || lowerTitle.includes('review')) {
    return FileText
  }
  if (lowerTitle.includes('launch') || lowerTitle.includes('product')) {
    return Rocket
  }
  return MessageSquare
}

export default function Sidebar({ width, isResizing, onStartResize }) {
  const navigate = useNavigate()
  const { sessionId } = useParams()
  const { user, logout } = useAuthStore()
  const {
    sessions,
    currentSession,
    createSession,
    deleteSession,
    selectSession,
    clearCurrentSession,
  } = useChatStore()

  const handleNewConversation = async () => {
    clearCurrentSession()
    navigate('/')
  }

  const handleSelectSession = async (id) => {
    await selectSession(id)
    navigate(`/chat/${id}`)
  }

  const handleDeleteSession = async (e, id) => {
    e.stopPropagation()
    await deleteSession(id)
    if (currentSession?.id === id) {
      navigate('/')
    }
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  return (
    <aside 
      className="relative bg-dark-300 flex flex-col border-r border-gray-800"
      style={{ width: `${width}px`, minWidth: `${width}px` }}
    >
      {/* Resize Handle */}
      <ResizeHandle 
        position="right" 
        isResizing={isResizing}
        onMouseDown={onStartResize}
      />
      {/* Logo */}
      <div className="p-4 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-gradient-to-br from-pink-500 to-purple-600 rounded-xl flex items-center justify-center">
            <Brain className="w-6 h-6 text-white" />
          </div>
          <span className="text-xl font-bold text-white">MemoryBot AI</span>
        </div>
      </div>

      {/* New Conversation Button */}
      <div className="p-4">
        <button
          onClick={handleNewConversation}
          className="w-full bg-primary-600 hover:bg-primary-700 text-white font-medium py-3 px-4 rounded-xl flex items-center justify-center gap-2 transition-colors"
        >
          <Plus className="w-5 h-5" />
          New Conversation
        </button>
      </div>

      {/* Sessions List */}
      <nav className="flex-1 overflow-y-auto px-2 pb-4">
        {sessions.map((session) => {
          const Icon = getSessionIcon(session.title)
          const isActive = currentSession?.id === session.id || sessionId === session.id

          return (
            <div
              key={session.id}
              onClick={() => handleSelectSession(session.id)}
              className={clsx(
                'group flex items-center gap-3 px-3 py-3 rounded-xl cursor-pointer mb-1 transition-colors',
                isActive
                  ? 'bg-primary-600/20 text-white'
                  : 'text-gray-300 hover:bg-dark-200'
              )}
            >
              <Icon
                className={clsx(
                  'w-5 h-5 flex-shrink-0',
                  isActive ? 'text-primary-400' : 'text-gray-500'
                )}
              />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{session.title}</p>
                <p className="text-xs text-gray-500 truncate">
                  {session.message_count} messages
                </p>
              </div>
              <button
                onClick={(e) => handleDeleteSession(e, session.id)}
                className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-500/20 rounded transition-all"
              >
                <Trash2 className="w-4 h-4 text-red-400" />
              </button>
            </div>
          )
        })}

        {sessions.length === 0 && (
          <div className="text-center text-gray-500 py-8">
            <MessageSquare className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p className="text-sm">No conversations yet</p>
          </div>
        )}
      </nav>

      {/* User Profile */}
      <div className="p-4 border-t border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-cyan-500 rounded-full flex items-center justify-center">
            <User className="w-5 h-5 text-white" />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-white truncate">
              {user?.full_name || user?.email?.split('@')[0] || 'User'}
            </p>
            <p className="text-xs text-gray-500 truncate">{user?.email}</p>
          </div>
          <button
            onClick={handleLogout}
            className="p-2 text-gray-400 hover:text-white hover:bg-dark-200 rounded-lg transition-colors"
            title="Logout"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </div>
    </aside>
  )
}
