import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import authService from '../services/auth'
import { useChatStore } from './chatStore'

export const useAuthStore = create(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,

      /**
       * Login user
       */
      login: async (email, password) => {
        set({ isLoading: true, error: null })
        
        try {
          const data = await authService.login(email, password)
          
          localStorage.setItem('memorybot_token', data.access_token)
          localStorage.setItem('memorybot_refresh_token', data.refresh_token)
          
          // Fetch user profile
          const user = await authService.getCurrentUser()
          
          set({
            token: data.access_token,
            refreshToken: data.refresh_token,
            user,
            isAuthenticated: true,
            isLoading: false,
          })
          
          // Reset chat store and fetch fresh data for this user
          const chatStore = useChatStore.getState()
          chatStore.resetStore()
          // Fetch sessions after a small delay to ensure token is set
          setTimeout(() => {
            chatStore.fetchSessions()
            chatStore.fetchLongTermMemories()
          }, 100)
          
          return true
        } catch (error) {
          set({
            error: error.response?.data?.detail || 'Login failed',
            isLoading: false,
          })
          return false
        }
      },

      /**
       * Register user
       */
      register: async (email, password, fullName) => {
        set({ isLoading: true, error: null })
        
        try {
          await authService.register(email, password, fullName)
          
          // Auto-login after registration
          return await get().login(email, password)
        } catch (error) {
          set({
            error: error.response?.data?.detail || 'Registration failed',
            isLoading: false,
          })
          return false
        }
      },

      /**
       * Logout user
       */
      logout: async () => {
        await authService.logout()
        
        localStorage.removeItem('memorybot_token')
        localStorage.removeItem('memorybot_refresh_token')
        
        // Clear chat data
        useChatStore.getState().resetStore()
        
        set({
          user: null,
          token: null,
          refreshToken: null,
          isAuthenticated: false,
          error: null,
        })
      },

      /**
       * Initialize auth state from stored tokens
       */
      initialize: async () => {
        const token = localStorage.getItem('memorybot_token')
        
        if (token) {
          set({ isLoading: true })
          
          try {
            const user = await authService.getCurrentUser()
            
            set({
              token,
              refreshToken: localStorage.getItem('memorybot_refresh_token'),
              user,
              isAuthenticated: true,
              isLoading: false,
            })
          } catch (error) {
            // Token invalid, clear storage
            localStorage.removeItem('memorybot_token')
            localStorage.removeItem('memorybot_refresh_token')
            
            set({
              user: null,
              token: null,
              refreshToken: null,
              isAuthenticated: false,
              isLoading: false,
            })
          }
        }
      },

      /**
       * Clear error
       */
      clearError: () => set({ error: null }),
    }),
    {
      name: 'memorybot-auth',
      partialize: (state) => ({
        token: state.token,
        refreshToken: state.refreshToken,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)

export default useAuthStore
