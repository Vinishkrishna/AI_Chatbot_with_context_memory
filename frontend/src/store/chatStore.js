import { create } from 'zustand'
import chatService from '../services/chat'
import memoryService from '../services/memory'

export const useChatStore = create((set, get) => ({
  // Sessions
  sessions: [],
  currentSession: null,
  
  // Messages
  messages: [],
  
  // Memories
  activeMemories: [],
  longTermMemories: [],
  
  // UI State
  isLoading: false,
  isSending: false,
  error: null,
  memoriesLoading: false,

  /**
   * Fetch all sessions
   */
  fetchSessions: async () => {
    set({ isLoading: true, error: null })
    
    try {
      const sessions = await chatService.getSessions()
      set({ sessions, isLoading: false })
    } catch (error) {
      set({
        error: error.response?.data?.detail || 'Failed to fetch sessions',
        isLoading: false,
      })
    }
  },

  /**
   * Select and load a session
   */
  selectSession: async (sessionId) => {
    set({ isLoading: true, error: null })
    
    try {
      const data = await chatService.getSession(sessionId)
      
      set({
        currentSession: data.session,
        messages: data.messages,
        isLoading: false,
      })
      
      // Fetch short-term memories for this session
      get().fetchShortTermMemories(sessionId)
    } catch (error) {
      set({
        error: error.response?.data?.detail || 'Failed to load session',
        isLoading: false,
      })
    }
  },

  /**
   * Create a new session
   */
  createSession: async (title = 'New Conversation') => {
    try {
      const session = await chatService.createSession(title)
      
      set((state) => ({
        sessions: [session, ...state.sessions],
        currentSession: session,
        messages: [],
        activeMemories: [],
      }))
      
      return session
    } catch (error) {
      set({
        error: error.response?.data?.detail || 'Failed to create session',
      })
      return null
    }
  },

  /**
   * Delete a session
   */
  deleteSession: async (sessionId) => {
    try {
      await chatService.deleteSession(sessionId)
      
      set((state) => {
        const sessions = state.sessions.filter((s) => s.id !== sessionId)
        const currentSession =
          state.currentSession?.id === sessionId ? null : state.currentSession
        
        return {
          sessions,
          currentSession,
          messages: currentSession ? state.messages : [],
          activeMemories: currentSession ? state.activeMemories : [],
        }
      })
    } catch (error) {
      set({
        error: error.response?.data?.detail || 'Failed to delete session',
      })
    }
  },

  /**
   * Send a message
   */
  sendMessage: async (content) => {
    const { currentSession } = get()
    
    set({ isSending: true, error: null })
    
    // Optimistically add user message
    const tempUserMessage = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content,
      timestamp: new Date().toISOString(),
      metadata: {},
    }
    
    set((state) => ({
      messages: [...state.messages, tempUserMessage],
    }))
    
    try {
      const response = await chatService.sendMessage(
        content,
        currentSession?.id
      )
      
      // Update with actual messages
      set((state) => {
        // Remove temp message and add real ones
        const messages = state.messages.filter(
          (m) => m.id !== tempUserMessage.id
        )
        
        return {
          messages: [...messages, response.message, response.response],
          currentSession: state.currentSession || {
            id: response.session_id,
            title: content.substring(0, 50),
            message_count: 2,
            is_active: true,
          },
          activeMemories: response.memories_used || [],
          isSending: false,
        }
      })
      
      // If this was a new session, add it to sessions list
      if (!currentSession) {
        set((state) => ({
          sessions: [
            {
              id: response.session_id,
              title: content.substring(0, 50) + (content.length > 50 ? '...' : ''),
              message_count: 2,
              is_active: true,
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
            ...state.sessions,
          ],
        }))
      }
      
      return response
    } catch (error) {
      // Remove optimistic message on error
      set((state) => ({
        messages: state.messages.filter((m) => m.id !== tempUserMessage.id),
        error: error.response?.data?.detail || 'Failed to send message',
        isSending: false,
      }))
      return null
    }
  },

  /**
   * Fetch short-term memories for current session
   */
  fetchShortTermMemories: async (sessionId) => {
    set({ memoriesLoading: true })
    
    try {
      const data = await memoryService.getShortTermContext(sessionId)
      set({
        activeMemories: data.messages || [],
        memoriesLoading: false,
      })
    } catch (error) {
      set({ memoriesLoading: false })
    }
  },

  /**
   * Fetch long-term memories
   */
  fetchLongTermMemories: async () => {
    set({ memoriesLoading: true })
    
    try {
      const data = await memoryService.getLongTermMemories()
      set({
        longTermMemories: data.facts || [],
        memoriesLoading: false,
      })
    } catch (error) {
      set({ memoriesLoading: false })
    }
  },

  /**
   * Clear current session
   */
  clearCurrentSession: () => {
    set({
      currentSession: null,
      messages: [],
      activeMemories: [],
    })
  },

  /**
   * Clear error
   */
  clearError: () => set({ error: null }),

  /**
   * Reset store (for logout)
   */
  resetStore: () => set({
    sessions: [],
    currentSession: null,
    messages: [],
    activeMemories: [],
    longTermMemories: [],
    isLoading: false,
    isSending: false,
    error: null,
    memoriesLoading: false,
  }),
}))

export default useChatStore
