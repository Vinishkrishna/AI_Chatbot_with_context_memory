import { useEffect, useState, useCallback } from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate, useNavigate } from 'react-router-dom'
import { useAuthStore } from './store/authStore'
import Layout from './components/Layout/Layout'
import Login from './components/Auth/Login'
import Register from './components/Auth/Register'
import ChatWindow from './components/Chat/ChatWindow'
import SessionTimeoutWarning from './components/SessionTimeoutWarning'
import { useTokenManager } from './hooks/useTokenManager'

function PrivateRoute({ children }) {
  const { isAuthenticated, token } = useAuthStore()
  
  if (!isAuthenticated || !token) {
    return <Navigate to="/login" replace />
  }
  
  return children
}

function PublicRoute({ children }) {
  const { isAuthenticated, token } = useAuthStore()
  
  if (isAuthenticated && token) {
    return <Navigate to="/" replace />
  }
  
  return children
}

// Token manager wrapper component (needs to be inside Router for useNavigate)
function TokenManagerWrapper({ children }) {
  const [showWarning, setShowWarning] = useState(false)
  const navigate = useNavigate()
  const logout = useAuthStore((state) => state.logout)
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)

  const handleSessionWarning = useCallback(() => {
    if (isAuthenticated) {
      setShowWarning(true)
    }
  }, [isAuthenticated])

  const handleSessionExpired = useCallback(() => {
    setShowWarning(false)
    logout()
    navigate('/login')
  }, [logout, navigate])

  const { extendSession } = useTokenManager(handleSessionWarning, handleSessionExpired)

  const handleExtendSession = useCallback(async () => {
    const success = await extendSession()
    if (success) {
      setShowWarning(false)
    } else {
      handleSessionExpired()
    }
  }, [extendSession, handleSessionExpired])

  const handleLogoutNow = useCallback(() => {
    setShowWarning(false)
    logout()
    navigate('/login')
  }, [logout, navigate])

  return (
    <>
      {children}
      <SessionTimeoutWarning
        isOpen={showWarning}
        onExtend={handleExtendSession}
        onLogout={handleLogoutNow}
        countdown={120}
      />
    </>
  )
}

function App() {
  const [isInitialized, setIsInitialized] = useState(false)
  const initialize = useAuthStore((state) => state.initialize)
  const isLoading = useAuthStore((state) => state.isLoading)

  useEffect(() => {
    const initAuth = async () => {
      await initialize()
      setIsInitialized(true)
    }
    initAuth()
  }, [initialize])

  // Show loading while initializing auth
  if (!isInitialized || isLoading) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-500 mx-auto mb-4"></div>
          <p className="text-gray-400">Loading...</p>
        </div>
      </div>
    )
  }

  return (
    <Router>
      <TokenManagerWrapper>
        <Routes>
          {/* Public routes */}
          <Route
            path="/login"
            element={
              <PublicRoute>
                <Login />
              </PublicRoute>
            }
          />
          <Route
            path="/register"
            element={
              <PublicRoute>
                <Register />
              </PublicRoute>
            }
          />
          
          {/* Protected routes */}
          <Route
            path="/"
            element={
              <PrivateRoute>
                <Layout>
                  <ChatWindow />
                </Layout>
              </PrivateRoute>
            }
          />
          <Route
            path="/chat/:sessionId"
            element={
              <PrivateRoute>
                <Layout>
                  <ChatWindow />
                </Layout>
              </PrivateRoute>
            }
          />
          
          {/* Catch all */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </TokenManagerWrapper>
    </Router>
  )
}

export default App
