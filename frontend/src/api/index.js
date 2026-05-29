import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// ── MT5 ────────────────────────────────────────────────────────────────────────
export const getMT5Account    = () => api.get('/mt5/account').then(r => r.data)
export const connectMT5       = (data) => api.post('/mt5/connect', data).then(r => r.data)

// ── Telegram ───────────────────────────────────────────────────────────────────
export const getTelegramStatus  = () => api.get('/telegram/status').then(r => r.data)
export const connectTelegram    = (data) => api.post('/telegram/connect', data).then(r => r.data)
export const getTelegramDialogs = () => api.get('/telegram/dialogs').then(r => r.data)
export const getChannelHistory  = (channel, limit = 100) =>
  api.get('/telegram/history', { params: { channel, limit } }).then(r => r.data)

// ── Settings ───────────────────────────────────────────────────────────────────
export const getSettings    = () => api.get('/settings').then(r => r.data)
export const updateSettings = (data) => api.put('/settings', data).then(r => r.data)

// ── Channels ───────────────────────────────────────────────────────────────────
export const getChannels      = () => api.get('/channels').then(r => r.data)
export const createChannel    = (data) => api.post('/channels', data).then(r => r.data)
export const updateChannel    = (id, data) => api.put(`/channels/${id}`, data).then(r => r.data)
export const deleteChannel    = (id) => api.delete(`/channels/${id}`).then(r => r.data)

// ── Signals ────────────────────────────────────────────────────────────────────
export const getSignals = (limit = 100, channel_id = null, start = null, end = null) => {
  const params = { limit }
  if (channel_id) params.channel_id = channel_id
  if (start) params.start = start
  if (end)   params.end   = end
  return api.get('/signals', { params }).then(r => r.data)
}
export const postManualSignal = (text, execute = true, channel_id = null) =>
  api.post('/signals/manual', { text, execute, channel_id }).then(r => r.data)

export const setSignalSL = (id, sl) =>
  api.post(`/signals/${id}/set_sl`, { sl }).then(r => r.data)

// ── Trades (all from MT5 directly) ────────────────────────────────────────────
export const getMT5Positions     = () => api.get('/trades/open').then(r => r.data)
export const getMT5PendingOrders = () => api.get('/trades/pending').then(r => r.data)
export const getMT5History       = (hours = 24) => api.get('/trades/history', { params: { hours } }).then(r => r.data)
export const getTradeStats = ({ hours = 24, from_date = null, to_date = null } = {}) => {
  const params = { hours }
  if (from_date) params.from_date = from_date
  if (to_date)   params.to_date   = to_date
  return api.get('/trades/stats', { params }).then(r => r.data)
}
export const closeTrade          = (ticket) => api.post(`/trades/${ticket}/close`).then(r => r.data)
export const closeAllTrades      = () => api.post('/trades/close_all').then(r => r.data)
export const cancelMT5PendingOrder = (ticket) => api.delete(`/trades/pending/${ticket}`).then(r => r.data)
export const cancelAllPendingOrders = () => api.post('/trades/cancel_all_pending').then(r => r.data)

// ── Dashboard ──────────────────────────────────────────────────────────────────
export const getDashboard = () => api.get('/dashboard').then(r => r.data)

export default api
