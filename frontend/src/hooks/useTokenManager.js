import { useEffect, useRef, useCallback } from 'react'
import { useAuthStore } from '../store/authStore'
import { jwtDecode } from 'jwt-decode'
import axios from 'axios'

// Configuration
const CONFIG = {
  REFRESH_BEFORE_EXPIRY_MS: 5 * 60 * 1000, // Refresh 5 minutes before expiry
  WARNING_BEFORE_EXPIRY_MS: 2 * 60 * 1000, // Show warning 2 minutes before expiry
  ACTIVITY_DEBOUNCE_MS: 30 * 1000, // Check activity every 30 seconds
  IDLE_TIMEOUT_MS: 15 * 60 * 1000, // Consider idle after 15 minutes of no activity
}

// API base URL
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

/**
 * Hook to manage token lifecycle
 * - Proactive refresh before expiry
 * - Session timeout warning
 * - Activity-based refresh
 */
export function useTokenManager(onSessionWarning, onSessionExpired) {
  const { token, refreshToken, isAuthenticated, logout } = useAuthStore()
  
  const refreshTimeoutRef = useRef(null)
  const warningTimeoutRef = useRef(null)
  const lastActivityRef = useRef(Date.now())
  const activityCheckIntervalRef = useRef(null)
  const isRefreshingRef = useRef(false)

  /**
   * Decode JWT and get expiration time
   */
  const getTokenExpiry = useCallback((tokenStr) => {
    try {
      const decoded = jwtDecode(tokenStr)
      return decoded.exp * 1000 // Convert to milliseconds
    } catch {
      return null
    }
  }, [])

  /**
   * Refresh the access token
   * Uses direct axios call to avoid interceptor issues
   */
  const performTokenRefresh = useCallback(async () => {
    if (!refreshToken || isRefreshingRef.current) return false
    
    isRefreshingRef.current = true

    try {
      const response = await axios.post(`${API_URL}/auth/refresh`, {
        refresh_token: refreshToken,
      })
      
      const { access_token, refresh_token: newRefreshToken } = response.data
      
      localStorage.setItem('memorybot_token', access_token)
      localStorage.setItem('memorybot_refresh_token', newRefreshToken)
      
      // Update store
      useAuthStore.setState({
        token: access_token,
        refreshToken: newRefreshToken,
      })

      console.log('Token refreshed successfully (proactive)')
      isRefreshingRef.current = false
      return true
    } catch (error) {
      console.error('Token refresh failed:', error)
      isRefreshingRef.current = false
      return false
    }
  }, [refreshToken])

  /**
   * Schedule proactive token refresh
   */
  const scheduleTokenRefresh = useCallback(() => {
    if (!token) return

    // Clear existing timeout
    if (refreshTimeoutRef.current) {
      clearTimeout(refreshTimeoutRef.current)
    }

    const expiryTime = getTokenExpiry(token)
    if (!expiryTime) return

    const now = Date.now()
    const timeUntilExpiry = expiryTime - now
    const refreshTime = timeUntilExpiry - CONFIG.REFRESH_BEFORE_EXPIRY_MS

    if (refreshTime > 0) {
      refreshTimeoutRef.current = setTimeout(async () => {
        const success = await performTokenRefresh()
        if (success) {
          // Reschedule for the new token
          scheduleTokenRefresh()
        } else {
          // Refresh failed, trigger expiry
          onSessionExpired?.()
          logout()
        }
      }, refreshTime)

      console.log(`Token refresh scheduled in ${Math.round(refreshTime / 1000 / 60)} minutes`)
    } else if (timeUntilExpiry > 0) {
      // Token expires soon, refresh immediately
      performTokenRefresh()
    }
  }, [token, getTokenExpiry, performTokenRefresh, onSessionExpired, logout])

  /**
   * Schedule session warning
   */
  const scheduleSessionWarning = useCallback(() => {
    if (!token) return

    // Clear existing timeout
    if (warningTimeoutRef.current) {
      clearTimeout(warningTimeoutRef.current)
    }

    const expiryTime = getTokenExpiry(token)
    if (!expiryTime) return

    const now = Date.now()
    const timeUntilExpiry = expiryTime - now
    const warningTime = timeUntilExpiry - CONFIG.WARNING_BEFORE_EXPIRY_MS

    if (warningTime > 0) {
      warningTimeoutRef.current = setTimeout(() => {
        // Only show warning if user hasn't been active recently
        const timeSinceActivity = Date.now() - lastActivityRef.current
        if (timeSinceActivity > CONFIG.ACTIVITY_DEBOUNCE_MS) {
          onSessionWarning?.()
        }
      }, warningTime)
    }
  }, [token, getTokenExpiry, onSessionWarning])

  /**
   * Track user activity
   */
  const handleActivity = useCallback(() => {
    lastActivityRef.current = Date.now()
  }, [])

  /**
   * Check for idle state and refresh if active
   */
  const checkActivityAndRefresh = useCallback(() => {
    if (!isAuthenticated || !token) return

    const now = Date.now()
    const timeSinceActivity = now - lastActivityRef.current
    const expiryTime = getTokenExpiry(token)

    if (!expiryTime) return

    const timeUntilExpiry = expiryTime - now

    // If user is active and token expires soon, refresh proactively
    if (timeSinceActivity < CONFIG.IDLE_TIMEOUT_MS && 
        timeUntilExpiry < CONFIG.REFRESH_BEFORE_EXPIRY_MS * 2) {
      performTokenRefresh()
    }
  }, [isAuthenticated, token, getTokenExpiry, performTokenRefresh])

  /**
   * Extend session (called when user clicks "Stay logged in")
   */
  const extendSession = useCallback(async () => {
    const success = await performTokenRefresh()
    if (success) {
      scheduleTokenRefresh()
      scheduleSessionWarning()
    }
    return success
  }, [performTokenRefresh, scheduleTokenRefresh, scheduleSessionWarning])

  // Set up activity listeners
  useEffect(() => {
    if (!isAuthenticated) return

    const events = ['mousedown', 'keydown', 'scroll', 'touchstart', 'mousemove']
    
    // Debounced activity handler
    let activityTimeout = null
    const debouncedActivity = () => {
      if (activityTimeout) return
      handleActivity()
      activityTimeout = setTimeout(() => {
        activityTimeout = null
      }, 1000) // Debounce to 1 second
    }

    events.forEach(event => {
      window.addEventListener(event, debouncedActivity, { passive: true })
    })

    // Set up activity check interval
    activityCheckIntervalRef.current = setInterval(
      checkActivityAndRefresh,
      CONFIG.ACTIVITY_DEBOUNCE_MS
    )

    return () => {
      events.forEach(event => {
        window.removeEventListener(event, debouncedActivity)
      })
      if (activityTimeout) clearTimeout(activityTimeout)
      if (activityCheckIntervalRef.current) {
        clearInterval(activityCheckIntervalRef.current)
      }
    }
  }, [isAuthenticated, handleActivity, checkActivityAndRefresh])

  // Schedule refresh and warning when token changes
  useEffect(() => {
    if (isAuthenticated && token) {
      scheduleTokenRefresh()
      scheduleSessionWarning()
    }

    return () => {
      if (refreshTimeoutRef.current) clearTimeout(refreshTimeoutRef.current)
      if (warningTimeoutRef.current) clearTimeout(warningTimeoutRef.current)
    }
  }, [isAuthenticated, token, scheduleTokenRefresh, scheduleSessionWarning])

  return {
    extendSession,
    lastActivity: lastActivityRef.current,
  }
}

export default useTokenManager
