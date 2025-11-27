/**
 * API Configuration
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1'

export const config = {
  apiBaseUrl: API_BASE_URL,
  tokenKey: 'memorybot_token',
  refreshTokenKey: 'memorybot_refresh_token',
}

export default config
