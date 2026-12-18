import React, {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  useCallback,
} from 'react'
import api, {
  getStoredToken,
  getStoredUser,
  setStoredToken,
  setStoredUser,
  refreshAccessToken,
  extractErrorMessage,
} from './api.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken())
  const [user, setUser] = useState(() => getStoredUser())
  const [loading, setLoading] = useState(false)
  const [bootstrapped, setBootstrapped] = useState(false)

  // On mount, if we have a token in localStorage, verify via /auth/me.
  useEffect(() => {
    let cancelled = false
    ;(async () => {
      const storedToken = getStoredToken()
      if (storedToken) {
        try {
          const resp = await api.get('/auth/me')
          if (!cancelled) {
            setUser(resp.data)
            setStoredUser(resp.data)
          }
        } catch {
          // Try silent refresh
          try {
            const newToken = await refreshAccessToken()
            if (!cancelled) {
              setToken(newToken)
              const resp = await api.get('/auth/me')
              if (!cancelled) {
                setUser(resp.data)
                setStoredUser(resp.data)
              }
            }
          } catch {
            if (!cancelled) {
              setToken(null)
              setUser(null)
              setStoredToken(null)
              setStoredUser(null)
            }
          }
        }
      }
      if (!cancelled) setBootstrapped(true)
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const login = useCallback(async (username, password) => {
    setLoading(true)
    try {
      const resp = await api.post('/auth/login', { username, password })
      const { access_token, user: u } = resp.data || {}
      if (!access_token || !u) {
        throw new Error('Malformed login response')
      }
      setStoredToken(access_token)
      setStoredUser(u)
      setToken(access_token)
      setUser(u)
      return u
    } catch (err) {
      throw new Error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  const logout = useCallback(async () => {
    try {
      await api.post('/auth/logout').catch(() => {})
    } finally {
      setStoredToken(null)
      setStoredUser(null)
      setToken(null)
      setUser(null)
    }
  }, [])

  const refreshTokenFn = useCallback(async () => {
    try {
      const newToken = await refreshAccessToken()
      setToken(newToken)
      return newToken
    } catch (err) {
      setToken(null)
      setUser(null)
      setStoredToken(null)
      setStoredUser(null)
      throw err
    }
  }, [])

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      bootstrapped,
      isAuthenticated: !!token && !!user,
      login,
      logout,
      refreshToken: refreshTokenFn,
    }),
    [user, token, loading, bootstrapped, login, logout, refreshTokenFn]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return ctx
}
