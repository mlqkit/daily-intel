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

  deals: (params) => http.get('/admin/deals', { params }),
  createDeal: (payload) => http.post('/admin/deals', payload),
  updateDeal: (id, payload) => http.patch(`/admin/deals/${id}`, payload),
  deleteDeal: (id) => http.delete(`/admin/deals/${id}`),
  bulkDeleteDeals: (ids) => http.post('/admin/deals/bulk-delete', { ids }),
  collectDeals: (source) => http.post('/admin/deals/collect', null, { params: { source }, timeout: 120000 }),
  testDeals: (source, payload) => http.post('/admin/deals/test', payload, { params: { source }, timeout: 60000 }),
  taobaoMaterials: (payload, refresh = false) =>
    http.post('/admin/deals/taobao/materials', payload || {}, {
      params: refresh ? { refresh: true } : undefined,
      timeout: 60000,
    }),

  dealCategories: () => http.get('/admin/deal-categories'),
  createDealCategory: (payload) => http.post('/admin/deal-categories', payload),
  updateDealCategory: (id, payload) => http.patch(`/admin/deal-categories/${id}`, payload),
  deleteDealCategory: (id) => http.delete(`/admin/deal-categories/${id}`),

  dealTags: () => http.get('/admin/deal-tags'),
  createDealTag: (payload) => http.post('/admin/deal-tags', payload),
  deleteDealTag: (id) => http.delete(`/admin/deal-tags/${id}`),

  dealConfig: () => http.get('/admin/deal-config'),
  saveDealConfig: (payload) => http.put('/admin/deal-config', payload),
  dealClickStats: (days = 14) => http.get('/admin/deal-clicks/stats', { params: { days } }),

  dealOrders: (params) => http.get('/admin/deal-orders', { params }),
  dealOrderStats: (days = 30) => http.get('/admin/deal-orders/stats', { params: { days } }),
  syncDealOrders: (days) => http.post('/admin/deal-orders/sync', null, { params: { days }, timeout: 180000 }),

  collect: (task) => http.post('/admin/collect', null, { params: { task } }),
}

export default http
