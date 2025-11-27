import { useState, useCallback, useEffect } from 'react'

/**
 * Hook for resizable panels
 * @param {string} storageKey - localStorage key to persist width
 * @param {number} defaultWidth - default width in pixels
 * @param {number} minWidth - minimum width in pixels
 * @param {number} maxWidth - maximum width in pixels
 */
export function useResizable(storageKey, defaultWidth, minWidth = 200, maxWidth = 400) {
  const [width, setWidth] = useState(() => {
    const saved = localStorage.getItem(storageKey)
    return saved ? parseInt(saved, 10) : defaultWidth
  })
  const [isResizing, setIsResizing] = useState(false)

  const startResizing = useCallback(() => {
    setIsResizing(true)
  }, [])

  const stopResizing = useCallback(() => {
    setIsResizing(false)
  }, [])

  const resize = useCallback(
    (newWidth) => {
      const clampedWidth = Math.min(Math.max(newWidth, minWidth), maxWidth)
      setWidth(clampedWidth)
      localStorage.setItem(storageKey, clampedWidth.toString())
    },
    [storageKey, minWidth, maxWidth]
  )

  useEffect(() => {
    if (!isResizing) return

    const handleMouseUp = () => {
      stopResizing()
    }

    document.addEventListener('mouseup', handleMouseUp)
    document.addEventListener('mouseleave', handleMouseUp)

    return () => {
      document.removeEventListener('mouseup', handleMouseUp)
      document.removeEventListener('mouseleave', handleMouseUp)
    }
  }, [isResizing, stopResizing])

  return {
    width,
    isResizing,
    startResizing,
    stopResizing,
    resize,
  }
}

export default useResizable
