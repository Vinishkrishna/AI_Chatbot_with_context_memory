import clsx from 'clsx'

/**
 * Resize handle component for draggable panel borders
 */
export default function ResizeHandle({ 
  position = 'right', 
  isResizing, 
  onMouseDown 
}) {
  return (
    <div
      className={clsx(
        'absolute top-0 bottom-0 w-1 cursor-col-resize z-10 group',
        'hover:bg-primary-500/50 transition-colors',
        position === 'right' ? 'right-0' : 'left-0',
        isResizing && 'bg-primary-500/70'
      )}
      onMouseDown={onMouseDown}
    >
      {/* Visual indicator on hover */}
      <div
        className={clsx(
          'absolute top-1/2 -translate-y-1/2 w-1 h-12 rounded-full',
          'opacity-0 group-hover:opacity-100 transition-opacity',
          position === 'right' ? '-right-0' : '-left-0',
          isResizing ? 'bg-primary-400' : 'bg-gray-500'
        )}
      />
    </div>
  )
}
