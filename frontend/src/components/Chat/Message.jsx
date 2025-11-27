import ReactMarkdown from 'react-markdown'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { format } from 'date-fns'
import { Bot, User, Bookmark, Copy, Check } from 'lucide-react'
import { useState } from 'react'
import clsx from 'clsx'

export default function Message({ message }) {
  const [copied, setCopied] = useState(false)
  const isUser = message.role === 'user'
  const timestamp = message.timestamp
    ? format(new Date(message.timestamp), 'h:mm a')
    : ''
  const confidence = message.metadata?.confidence_score
  const sources = message.metadata?.sources_used || []

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div
      className={clsx(
        'flex items-start gap-4 mb-6 animate-fade-in',
        isUser && 'flex-row-reverse'
      )}
    >
      {/* Avatar */}
      <div
        className={clsx(
          'w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0',
          isUser
            ? 'bg-gradient-to-br from-blue-500 to-cyan-500'
            : 'bg-gradient-to-br from-pink-500 to-purple-600'
        )}
      >
        {isUser ? (
          <User className="w-6 h-6 text-white" />
        ) : (
          <Bot className="w-6 h-6 text-white" />
        )}
      </div>

      {/* Message Content */}
      <div className={clsx('max-w-2xl', isUser && 'text-right')}>
        <div
          className={clsx(
            'rounded-2xl px-4 py-3',
            isUser
              ? 'bg-primary-600 text-white rounded-tr-none'
              : 'bg-dark-200 text-gray-100 rounded-tl-none'
          )}
        >
          {/* Markdown content */}
          <div className="prose prose-invert prose-sm max-w-none">
            <ReactMarkdown
              components={{
                code({ node, inline, className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '')
                  return !inline && match ? (
                    <SyntaxHighlighter
                      style={oneDark}
                      language={match[1]}
                      PreTag="div"
                      {...props}
                    >
                      {String(children).replace(/\n$/, '')}
                    </SyntaxHighlighter>
                  ) : (
                    <code className={className} {...props}>
                      {children}
                    </code>
                  )
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>

          {/* Memory source indicator */}
          {!isUser && sources.length > 0 && (
            <div className="mt-3 pt-3 border-t border-gray-700">
              <div className="flex items-center gap-2 text-xs text-gray-400">
                <Bookmark className="w-3 h-3" />
                <span>Retrieved from long-term memory</span>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div
          className={clsx(
            'flex items-center gap-3 mt-2 text-xs text-gray-500',
            isUser && 'justify-end'
          )}
        >
          <span>{timestamp}</span>

          {!isUser && (
            <>
              {confidence !== undefined && (
                <span className="text-green-400">
                  {Math.round(confidence * 100)}% confidence
                </span>
              )}
              <button
                onClick={handleCopy}
                className="flex items-center gap-1 hover:text-gray-300 transition-colors"
              >
                {copied ? (
                  <>
                    <Check className="w-3 h-3" />
                    Copied!
                  </>
                ) : (
                  <>
                    <Copy className="w-3 h-3" />
                    Copy
                  </>
                )}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
