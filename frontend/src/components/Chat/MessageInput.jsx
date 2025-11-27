import { useState } from 'react'
import { useChatStore } from '../../store/chatStore'
import { Send, Loader2 } from 'lucide-react'

export default function MessageInput() {
  const [message, setMessage] = useState('')
  const { sendMessage, isSending } = useChatStore()

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!message.trim() || isSending) return

    const content = message.trim()
    setMessage('')

    await sendMessage(content)
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  return (
    <div className="px-6 py-4 border-t border-gray-800 bg-dark-300">
      <form onSubmit={handleSubmit} className="relative">
        <textarea
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Type your message..."
          rows={1}
          className="w-full bg-dark-200 border border-gray-700 rounded-xl px-4 py-3 pr-14 text-white placeholder-gray-500 focus:outline-none focus:border-primary-500 resize-none transition-colors"
          style={{ minHeight: '50px', maxHeight: '150px' }}
          disabled={isSending}
        />

        <button
          type="submit"
          disabled={!message.trim() || isSending}
          className="absolute right-2 top-1/2 -translate-y-1/2 w-10 h-10 bg-primary-600 hover:bg-primary-700 disabled:bg-gray-700 disabled:cursor-not-allowed text-white rounded-lg flex items-center justify-center transition-colors"
        >
          {isSending ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            <Send className="w-5 h-5" />
          )}
        </button>
      </form>
    </div>
  )
}
