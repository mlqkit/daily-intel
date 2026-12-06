import axios from 'axios'

const http = axios.create({
  baseURL: '/api',
  timeout: 25000,
})

http.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const msg = err?.response?.data?.detail || err.message || '请求失败'
    return Promise.reject(new Error(typeof msg === 'string' ? msg : '请求失败'))
  },
)

export const api = {
  flashes: (params) => http.get('/flash', { params }),
  deals: (params) => http.get('/deals', { params }),
  dealFacets: () => http.get('/deals/facets'),
  quotes: () => http.get('/market/quotes'),
  kline: (symbol, limit = 120) => http.get(`/market/kline/${symbol}`, { params: { limit } }),
  goldCn: () => http.get('/market/gold-cn'),
  goldCnKline: (days = 30, code) =>
    http.get('/market/gold-cn/kline', { params: { days, code } }),
  goldCnIntraday: (code, bars = 300) =>
    http.get('/market/gold-cn/intraday', { params: { code, bars } }),
  fuelLocal: () => http.get('/fuel/local'),
  fuelAll: () => http.get('/fuel/all'),
  health: () => http.get('/admin/health'),
}

export default http
