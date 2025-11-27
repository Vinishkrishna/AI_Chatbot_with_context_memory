import { useRef, useEffect } from 'react'
import Message from './Message'
import { useChatStore } from '../../store/chatStore'
import { Bot, Loader2 } from 'lucide-react'

export default function MessageList({ messages, isLoading }) {
  const containerRef = useRef(null)
  const messagesEndRef = useRef(null)
  const { isSending } = useChatStore()

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages, isSending])

  if (messages.length === 0 && !isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center overflow-hidden">
        <div className="text-center max-w-md mx-auto px-4">
          <div className="w-20 h-20 bg-gradient-to-br from-pink-500/20 to-purple-600/20 rounded-2xl flex items-center justify-center mx-auto mb-6">
            <Bot className="w-10 h-10 text-pink-400" />
          </div>
          <h2 className="text-2xl font-bold text-white mb-3">
            Hello! I'm ready to help you
          </h2>
          <p className="text-gray-400 mb-6">
            I remember our conversations and learn from them. Ask me anything or
            continue where we left off!
          </p>
          <div className="flex flex-wrap justify-center gap-2">
            {[
              'What did we discuss last time?',
              'Help me with my project',
              'Remember this for later',
            ].map((suggestion) => (
              <button
                key={suggestion}
                className="bg-dark-200 hover:bg-dark-100 text-gray-300 text-sm px-4 py-2 rounded-lg transition-colors"
              >
                {suggestion}
              </button>
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div 
      ref={containerRef}
      className="flex-1 overflow-y-auto px-6 py-4 min-h-0"
      style={{ maxHeight: 'calc(100vh - 200px)' }}
    >
      {isLoading ? (
        <div className="flex items-center justify-center h-full">
          <Loader2 className="w-8 h-8 text-primary-500 animate-spin" />
        </div>
      ) : (
        <>
          {messages.map((message) => (
            <Message key={message.id} message={message} />
          ))}

          {/* Typing indicator */}
          {isSending && (
            <div className="flex items-start gap-4 mb-6 animate-fade-in">
              <div className="w-10 h-10 bg-gradient-to-br from-pink-500 to-purple-600 rounded-xl flex items-center justify-center flex-shrink-0">
                <Bot className="w-6 h-6 text-white" />
              </div>
              <div className="bg-dark-200 rounded-2xl rounded-tl-none px-4 py-3">
                <div className="flex gap-1">
                  <span className="w-2 h-2 bg-gray-400 rounded-full typing-dot" />
                  <span className="w-2 h-2 bg-gray-400 rounded-full typing-dot" />
                  <span className="w-2 h-2 bg-gray-400 rounded-full typing-dot" />
                </div>
              </div>
            </div>
          )}

          {/* Scroll anchor with padding */}
          <div ref={messagesEndRef} className="h-4" />
        </>
      )}
    </div>
  )
}
