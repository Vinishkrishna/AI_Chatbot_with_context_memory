import api from './api'

/**
 * Memory Service
 */
export const memoryService = {
  /**
   * Get short-term context for a session
   */
  async getShortTermContext(sessionId, query = null, limit = 10) {
    const params = { limit }
    if (query) params.query = query
    
    const response = await api.get(`/memory/short-term/${sessionId}`, { params })
    return response.data
  },

  /**
   * Get all long-term memories
   */
  async getLongTermMemories(limit = 50) {
    const response = await api.get('/memory/long-term', {
      params: { limit },
    })
    return response.data
  },

  /**
   * Create a long-term memory
   */
  async createLongTermMemory(content, importance = 0.5, metadata = {}) {
    const response = await api.post('/memory/long-term', {
      content,
      importance,
      memory_type: 'long_term',
      metadata,
    })
    return response.data
  },

  /**
   * Update a long-term memory
   */
  async updateLongTermMemory(memoryId, data) {
    const response = await api.put(`/memory/long-term/${memoryId}`, data)
    return response.data
  },

  /**
   * Delete a long-term memory
   */
  async deleteLongTermMemory(memoryId) {
    await api.delete(`/memory/long-term/${memoryId}`)
  },

  /**
   * Search memories
   */
  async searchMemories(query, memoryType = null, limit = 10, minRelevance = 0) {
    const params = { query, limit, min_relevance: minRelevance }
    if (memoryType) params.memory_type = memoryType
    
    const response = await api.get('/memory/search', { params })
    return response.data
  },
}

export default memoryService
