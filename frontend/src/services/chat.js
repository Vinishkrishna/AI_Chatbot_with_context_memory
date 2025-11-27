import api from './api'

/**
 * Chat Service
 */
export const chatService = {
  /**
   * Send a message to the chatbot
   */
  async sendMessage(message, sessionId = null) {
    const response = await api.post('/chat/message', {
      message,
      session_id: sessionId,
    })
    return response.data
  },

  /**
   * Get all sessions for current user
   */
  async getSessions(skip = 0, limit = 20, activeOnly = true) {
    const response = await api.get('/chat/sessions', {
      params: { skip, limit, active_only: activeOnly },
    })
    return response.data
  },

  /**
   * Get a specific session with messages
   */
  async getSession(sessionId) {
    const response = await api.get(`/chat/sessions/${sessionId}`)
    return response.data
  },

  /**
   * Create a new session
   */
  async createSession(title = 'New Conversation') {
    const response = await api.post('/chat/sessions', { title })
    return response.data
  },

  /**
   * Update a session
   */
  async updateSession(sessionId, data) {
    const response = await api.put(`/chat/sessions/${sessionId}`, data)
    return response.data
  },

  /**
   * Delete a session
   */
  async deleteSession(sessionId) {
    await api.delete(`/chat/sessions/${sessionId}`)
  },
}

export default chatService
