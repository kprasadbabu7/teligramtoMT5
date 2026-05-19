import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// Inject JWT token on every request
api.interceptors.request.use(cfg => {
  const token = localStorage.getItem('token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

// Auto-logout on 401 (skip for auth endpoints so login/register errors show properly)
api.interceptors.response.use(
  r => r,
  err => {
    const isAuthRoute = err.config?.url?.startsWith('/auth/')
    if (err.response?.status === 401 && !isAuthRoute) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// Auth
export const login = (email, password) =>
  api.post('/auth/login', { email, password }).then(r => r.data)
export const register = (email, password, name) =>
  api.post('/auth/register', { email, password, name }).then(r => r.data)
export const getMe = () => api.get('/auth/me').then(r => r.data)

// Admin
export const getAdminPackages = () => api.get('/admin/packages').then(r => r.data)
export const createPackage = (data) => api.post('/admin/packages', data).then(r => r.data)
export const updatePackage = (id, data) => api.patch(`/admin/packages/${id}`, data).then(r => r.data)
export const deletePackage = (id) => api.delete(`/admin/packages/${id}`).then(r => r.data)

export const getAdminUsers = () => api.get('/admin/users').then(r => r.data)
export const toggleUser = (id) => api.patch(`/admin/users/${id}/toggle`).then(r => r.data)

export const getAdminSubscriptions = () => api.get('/admin/subscriptions').then(r => r.data)
export const assignSubscription = (user_id, package_id) =>
  api.post('/admin/subscriptions', { user_id, package_id }).then(r => r.data)
export const revokeSubscription = (id) => api.delete(`/admin/subscriptions/${id}`).then(r => r.data)

// Signals
export const getSignals = (limit = 50, channelId, startDate, endDate) =>
  api.get('/signals/', { params: {
    limit,
    ...(channelId != null && { channel_id: channelId }),
    ...(startDate && { start_date: startDate }),
    ...(endDate && { end_date: endDate }),
  }}).then(r => r.data)
export const postManualSignal = (raw_text, auto_execute = true) =>
  api.post('/signals/manual', { raw_text, auto_execute }).then(r => r.data)

// Trades
export const getTrades = (limit = 100, status, channelId, startDate, endDate) =>
  api.get('/trades/', { params: {
    limit,
    ...(status && { status }),
    ...(channelId != null && { channel_id: channelId }),
    ...(startDate && { start_date: startDate }),
    ...(endDate && { end_date: endDate }),
  }}).then(r => r.data)
export const getTradeStats = () => api.get('/trades/stats').then(r => r.data)
export const closeTrade = (id) => api.post(`/trades/${id}/close`).then(r => r.data)
export const closeAllTrades = () => api.post('/trades/close-all').then(r => r.data)

// Channels
export const getChannels = () => api.get('/channels/').then(r => r.data)
export const createChannel = (data) => api.post('/channels/', data).then(r => r.data)
export const updateChannel = (id, data) => api.patch(`/channels/${id}`, data).then(r => r.data)
export const toggleChannel = (id) => api.post(`/channels/${id}/toggle`).then(r => r.data)
export const deleteChannel = (id) => api.delete(`/channels/${id}`).then(r => r.data)

// MT5
export const getMT5Account = () => api.get('/mt5/account').then(r => r.data)
export const connectMT5 = () => api.post('/mt5/connect').then(r => r.data)
export const getMT5Positions = () => api.get('/mt5/positions').then(r => r.data)
export const getMT5PendingOrders = () => api.get('/mt5/pending-orders').then(r => r.data)
export const cancelMT5PendingOrder = (ticket) => api.delete(`/mt5/pending-orders/${ticket}`).then(r => r.data)

// Telegram
export const getTelegramStatus = () => api.get('/telegram/status').then(r => r.data)
export const getTelegramDialogs = () => api.get('/telegram/dialogs').then(r => r.data)
