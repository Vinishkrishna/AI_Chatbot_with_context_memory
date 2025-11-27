import { useChatStore } from '../../store/chatStore'
import { format, formatDistanceToNow } from 'date-fns'
import { Brain, Clock, Database, Sparkles } from 'lucide-react'
import clsx from 'clsx'
import ResizeHandle from './ResizeHandle'

export default function MemoryPanel({ width, isResizing, onStartResize }) {
  const {
    currentSession,
    activeMemories,
    longTermMemories,
    memoriesLoading,
    messages,
  } = useChatStore()

  // Calculate session duration
  const sessionDuration = currentSession?.created_at
    ? formatDistanceToNow(new Date(currentSession.created_at), { addSuffix: false })
    : '0 min'

  // Count active memories
  const memoryCount = activeMemories.length + longTermMemories.length

  return (
    <aside 
      className="relative bg-dark-300 flex flex-col border-l border-gray-800"
      style={{ width: `${width}px`, minWidth: `${width}px` }}
    >
      {/* Resize Handle */}
      <ResizeHandle 
        position="left" 
        isResizing={isResizing}
        onMouseDown={onStartResize}
      />
      {/* Header */}
      <div className="p-4 border-b border-gray-800">
        <h2 className="text-lg font-semibold text-white mb-4">Active Memories</h2>
        <p className="text-sm text-gray-400">
          Context being used in this conversation
        </p>

        {/* Stats */}
        {currentSession && (
          <div className="flex gap-4 mt-4">
            <div className="flex items-center gap-2 bg-dark-200 px-3 py-2 rounded-lg">
              <Sparkles className="w-4 h-4 text-green-400" />
              <span className="text-sm text-gray-300">
                {memoryCount} memories active
              </span>
            </div>
            <div className="flex items-center gap-2 bg-dark-200 px-3 py-2 rounded-lg">
              <Clock className="w-4 h-4 text-gray-400" />
              <span className="text-sm text-gray-300">{sessionDuration}</span>
            </div>
          </div>
        )}
      </div>

      {/* Memory Lists */}
      <div className="flex-1 overflow-y-auto p-4 space-y-6">
        {/* Short-Term Context */}
        <section>
          <h3 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-3">
            Short-Term Context
          </h3>

          {activeMemories.length > 0 ? (
            <div className="space-y-2">
              {activeMemories.slice(0, 5).map((memory, index) => (
                <MemoryCard
                  key={memory.id || index}
                  memory={memory}
                  type="short"
                />
              ))}
            </div>
          ) : (
            <div className="text-sm text-gray-500 py-4 text-center">
              {currentSession
                ? 'No short-term memories yet'
                : 'Start a conversation to see context'}
            </div>
          )}
        </section>

        {/* Long-Term Knowledge */}
        <section>
          <h3 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-3">
            Long-Term Knowledge
          </h3>

          {longTermMemories.length > 0 ? (
            <div className="space-y-2">
              {longTermMemories.slice(0, 5).map((memory, index) => (
                <MemoryCard
                  key={memory.id || index}
                  memory={memory}
                  type="long"
                />
              ))}
            </div>
          ) : (
            <div className="text-sm text-gray-500 py-4 text-center">
              No long-term memories stored
            </div>
          )}
        </section>
      </div>
    </aside>
  )
}

function MemoryCard({ memory, type }) {
  const isShort = type === 'short'
  const importance = memory.importance || memory.relevance || 0.5
  const progressPercent = Math.round(importance * 100)

  // Parse content if it contains role prefix
  let displayContent = memory.content
  let topic = memory.topic || null

  if (displayContent?.startsWith('User:') || displayContent?.startsWith('Assistant:')) {
    displayContent = displayContent.split(':').slice(1).join(':').trim()
  }

  // Truncate long content
  if (displayContent?.length > 100) {
    displayContent = displayContent.substring(0, 100) + '...'
  }

  // Format time
  const timeAgo = memory.created_at
    ? formatDistanceToNow(new Date(memory.created_at), { addSuffix: true })
    : 'recently'

  return (
    <div
      className={clsx(
        'p-3 rounded-lg border-l-4',
        isShort
          ? 'bg-amber-500/10 border-amber-500'
          : 'bg-green-500/10 border-green-500'
      )}
    >
      <p className="text-sm text-white mb-2">{displayContent}</p>
      <p className="text-xs text-gray-500 mb-2">{timeAgo}</p>

      {/* Progress bar */}
      <div className="h-1 bg-dark-400 rounded-full overflow-hidden">
        <div
          className={clsx(
            'h-full rounded-full transition-all duration-500',
            isShort ? 'bg-amber-500' : 'bg-green-500'
          )}
          style={{ width: `${progressPercent}%` }}
        />
      </div>
    </div>
  )
}
