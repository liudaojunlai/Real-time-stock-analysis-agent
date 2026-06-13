import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

export async function searchStock(keyword) {
  const { data } = await api.get('/stock/search', { params: { keyword } })
  return data.results
}

export async function getQuote(symbol) {
  const { data } = await api.get(`/stock/quote/${symbol}`)
  return data
}

export async function getHistory(symbol, period = 'daily', startDate, endDate) {
  const params = { period }
  if (startDate) params.start_date = startDate
  if (endDate) params.end_date = endDate
  const { data } = await api.get(`/stock/history/${symbol}`, { params })
  return data
}

export async function getTechnicalIndicators(symbol, indicators = 'macd,kdj,rsi', period = 'daily') {
  const { data } = await api.get(`/analysis/technical/${symbol}`, { params: { indicators, period } })
  return data
}

export async function sendChat(message, history = []) {
  const { data } = await api.post('/chat/', { message, history })
  return data
}

export async function getAlerts() {
  const { data } = await api.get('/alert/')
  return data.alerts
}

export async function createAlert(symbol, alertType, threshold) {
  const { data } = await api.post('/alert/', { symbol, alert_type: alertType, threshold })
  return data
}

export async function deleteAlert(alertId) {
  const { data } = await api.delete(`/alert/${alertId}`)
  return data
}
