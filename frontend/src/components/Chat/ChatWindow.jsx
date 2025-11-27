import { useState, useRef, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { useChatStore } from '../../store/chatStore'
import MessageList from './MessageList'
import MessageInput from './MessageInput'
import { Clock, Sparkles } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

export default function ChatWindow() {
  const { sessionId } = useParams()
  const {
    currentSession,
    messages,
    activeMemories,
    isLoading,
    selectSession,
  } = useChatStore()

  // Load session if sessionId is in URL
  useEffect(() => {
    if (sessionId && sessionId !== currentSession?.id) {
      selectSession(sessionId)
    }
  }, [sessionId, currentSession?.id, selectSession])

  const memoryCount = activeMemories.length
  const sessionDuration = currentSession?.created_at
    ? formatDistanceToNow(new Date(currentSession.created_at), { addSuffix: false })
    : '0 min'

  return (
    <div className="flex-1 flex flex-col bg-dark-400 min-h-0 overflow-hidden">
      {/* Header */}
      <header className="px-6 py-4 border-b border-gray-800 bg-dark-300 flex-shrink-0">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-semibold text-white">
            {currentSession?.title || 'New Conversation'}
          </h1>

          {currentSession && (
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2 bg-dark-200 px-3 py-1.5 rounded-lg">
                <Sparkles className="w-4 h-4 text-green-400" />
                <span className="text-sm text-gray-300">
                  {memoryCount} memories active
                </span>
              </div>
              <div className="flex items-center gap-2 bg-dark-200 px-3 py-1.5 rounded-lg">
                <Clock className="w-4 h-4 text-gray-400" />
                <span className="text-sm text-gray-300">
                  Session: {sessionDuration}
                </span>
              </div>
            </div>
          )}
        </div>
      </header>

      {/* Messages */}
      <MessageList messages={messages} isLoading={isLoading} />

      {/* Input */}
      <MessageInput />
    </div>
  )
}
