import axios from 'axios'

const TOKEN_KEY = 'el_access_token'
const USER_KEY = 'el_user'

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export function getStoredUser() {
  const raw = localStorage.getItem(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

export function setStoredUser(user) {
  if (user) localStorage.setItem(USER_KEY, JSON.stringify(user))
  else localStorage.removeItem(USER_KEY)
}

const api = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
})

api.interceptors.request.use((config) => {
  const token = getStoredToken()
  if (token) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// --- Refresh logic ------------------------------------------------
let isRefreshing = false
let waiters = []

function subscribe(cb) {
  waiters.push(cb)
}

function broadcast(token) {
  waiters.forEach((cb) => cb(token))
  waiters = []
}

async function refreshAccessToken() {
  const resp = await axios.post('/api/v1/auth/refresh', null, {
    withCredentials: true,
  })
  const token = resp.data?.access_token
  if (!token) throw new Error('No access_token in refresh response')
  setStoredToken(token)
  return token
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config || {}
    const status = error.response?.status

    const isAuthCall =
      typeof original.url === 'string' &&
      (original.url.includes('/auth/login') ||
        original.url.includes('/auth/refresh') ||
        original.url.includes('/auth/logout'))

    if (status === 401 && !original._retry && !isAuthCall) {
      original._retry = true

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          subscribe((token) => {
            if (!token) {
              reject(error)
              return
            }
            original.headers = original.headers || {}
            original.headers.Authorization = `Bearer ${token}`
            resolve(api(original))
          })
        })
      }

      isRefreshing = true
      try {
        const newToken = await refreshAccessToken()
        broadcast(newToken)
        original.headers = original.headers || {}
        original.headers.Authorization = `Bearer ${newToken}`
        return api(original)
      } catch (refreshErr) {
        broadcast(null)
        setStoredToken(null)
        setStoredUser(null)
        if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
          window.location.href = '/login'
        }
        return Promise.reject(refreshErr)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  }
)

export function extractErrorMessage(err) {
  if (!err) return 'Unknown error'
  if (err.response?.data) {
    const d = err.response.data
    if (typeof d === 'string') return d
    if (d.detail) {
      if (typeof d.detail === 'string') return d.detail
      if (Array.isArray(d.detail)) {
        return d.detail.map((e) => e.msg || JSON.stringify(e)).join('; ')
      }
      if (typeof d.detail === 'object') {
        return JSON.stringify(d.detail)
      }
    }
    if (d.message) return d.message
    if (d.error) return d.error
  }
  return err.message || 'Request failed'
}

export { refreshAccessToken }
export default api
