import axios from 'axios'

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
    const msg =
      status === 401
        ? '令牌无效，请重新输入'
        : typeof detail === 'string'
          ? detail
          : err.message || '请求失败'
    const wrapped = new Error(msg)
    wrapped.status = status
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
