import { useEffect, useRef, useCallback } from 'react'
import Sidebar from './Sidebar'
import MemoryPanel from './MemoryPanel'
import { useChatStore } from '../../store/chatStore'
import { useAuthStore } from '../../store/authStore'
import { useResizable } from '../../hooks/useResizable'

export default function Layout({ children }) {
  const { fetchSessions, fetchLongTermMemories } = useChatStore()
  const { user, isAuthenticated } = useAuthStore()
  const lastUserId = useRef(null)

  // Resizable sidebar (left)
  const sidebar = useResizable('memorybot_sidebar_width', 256, 200, 350)
  
  // Resizable memory panel (right)
  const memoryPanel = useResizable('memorybot_memory_width', 288, 240, 400)
  
  // Fetch sessions when user changes (login/different user)
  useEffect(() => {
    if (isAuthenticated && user?.id) {
      // Fetch if user changed or first load
      if (lastUserId.current !== user.id) {
        lastUserId.current = user.id
        fetchSessions()
        fetchLongTermMemories()
      }
    } else {
      lastUserId.current = null
    }
  }, [isAuthenticated, user?.id, fetchSessions, fetchLongTermMemories])

  // Handle sidebar resize
  const handleSidebarMouseMove = useCallback(
    (e) => {
      if (sidebar.isResizing) {
        sidebar.resize(e.clientX)
      }
    },
    [sidebar]
  )

  // Handle memory panel resize
  const handleMemoryMouseMove = useCallback(
    (e) => {
      if (memoryPanel.isResizing) {
        memoryPanel.resize(window.innerWidth - e.clientX)
      }
    },
    [memoryPanel]
  )

  // Combined mouse move handler
  const handleMouseMove = useCallback(
    (e) => {
      handleSidebarMouseMove(e)
      handleMemoryMouseMove(e)
    },
    [handleSidebarMouseMove, handleMemoryMouseMove]
  )

  // Disable text selection while resizing
  const isAnyResizing = sidebar.isResizing || memoryPanel.isResizing
  
  return (
    <div 
      className="flex h-screen bg-dark-400"
      onMouseMove={handleMouseMove}
      style={{ userSelect: isAnyResizing ? 'none' : 'auto' }}
    >
      {/* Left Sidebar - Conversations */}
      <Sidebar 
        width={sidebar.width}
        isResizing={sidebar.isResizing}
        onStartResize={sidebar.startResizing}
      />
      
      {/* Main Content */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {children}
      </main>
      
      {/* Right Panel - Memory Display */}
      <MemoryPanel 
        width={memoryPanel.width}
        isResizing={memoryPanel.isResizing}
        onStartResize={memoryPanel.startResizing}
      />
    </div>
  )
}
