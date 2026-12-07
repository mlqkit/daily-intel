import axios from 'axios'
import { friendlyHttpMessage } from '../utils/errors'

const TOKEN_KEY = 'di_admin_token'

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || ''
  } catch {
    return ''
  }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* 忽略 */
  }
}

const http = axios.create({ baseURL: '/api', timeout: 30000 })

http.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers['X-Admin-Token'] = token
  return config
})

http.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const status = err?.response?.status
    const detail = err?.response?.data?.detail
    const technical = /^(Internal Server Error|Not Found|Bad Gateway|Service Unavailable|Gateway Timeout|Unauthorized|Forbidden|Method Not Allowed)$/i

    let msg
    if (status === 401) {
      msg = '令牌无效，请重新输入'
    } else if (!err?.response || typeof detail !== 'string' || !detail || technical.test(detail)) {
      // 连接失败、5xx 或框架默认英文错误，统一换成友好文案
      msg = friendlyHttpMessage(err, '请求失败，请稍后重试')
    } else {
      msg = detail
    }

    const wrapped = new Error(msg)
    wrapped.status = status
    wrapped.cause = err
    return Promise.reject(wrapped)
  },
)

export const adminApi = {
  health: () => http.get('/admin/health'),

  overview: () => http.get('/admin/stats/overview'),
  trend: (days = 14) => http.get('/admin/stats/trend', { params: { days } }),
  topPages: (days = 7) => http.get('/admin/stats/pages', { params: { days } }),
  sources: (days = 7) => http.get('/admin/stats/sources', { params: { days } }),
  devices: (days = 7) => http.get('/admin/stats/devices', { params: { days } }),
  regions: (days = 7) => http.get('/admin/stats/regions', { params: { days } }),
  realtime: (minutes = 5) => http.get('/admin/stats/realtime', { params: { minutes } }),
  recent: (limit = 20) => http.get('/admin/stats/recent', { params: { limit } }),

  rssSources: () => http.get('/admin/rss/sources'),
  createRss: (payload) => http.post('/admin/rss/sources', payload),
  updateRss: (id, payload) => http.patch(`/admin/rss/sources/${id}`, payload),
  deleteRss: (id) => http.delete(`/admin/rss/sources/${id}`),
  fetchRss: (id) => http.post(`/admin/rss/sources/${id}/fetch`),
  fetchAllRss: () => http.post('/admin/rss/fetch-all'),
  rssArticles: (params) => http.get('/admin/rss/articles', { params }),
  deleteRssArticle: (id) => http.delete(`/admin/rss/articles/${id}`),

  collect: (task) => http.post('/admin/collect', null, { params: { task } }),
}

export default http
