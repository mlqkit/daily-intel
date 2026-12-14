import { createRouter, createWebHistory } from 'vue-router'
import { reportPageView } from '../utils/track'

const routes = [
  {
    path: '/',
    name: 'home',
    component: () => import('../views/HomeView.vue'),
    meta: { title: '情报台' },
  },
  {
    path: '/flash',
    name: 'flash',
    component: () => import('../views/FlashView.vue'),
    meta: { title: '情报快讯' },
  },
  {
    path: '/deals',
    name: 'deals',
    component: () => import('../views/DealsView.vue'),
    meta: { title: '羊毛福利' },
  },
  {
    path: '/gold',
    name: 'gold',
    component: () => import('../views/GoldView.vue'),
    meta: { title: '今日黄金' },
  },
  {
    path: '/fuel',
    name: 'fuel',
    component: () => import('../views/FuelView.vue'),
    meta: { title: '各地油价' },
  },
  {
    path: '/admin',
    component: () => import('../views/admin/AdminLayout.vue'),
    meta: { title: '管理端', admin: true },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      {
        path: 'dashboard',
        name: 'admin-dashboard',
        component: () => import('../views/admin/DashboardView.vue'),
        meta: { title: '流量总览', admin: true },
      },
      {
        path: 'deals',
        name: 'admin-deals',
        component: () => import('../views/admin/DealsAdminView.vue'),
        meta: { title: '羊毛管理', admin: true },
      },
      {
        path: 'deal-stats',
        name: 'admin-deal-stats',
        component: () => import('../views/admin/DealStatsView.vue'),
        meta: { title: '点击统计', admin: true },
      },
      {
        path: 'deal-orders',
        name: 'admin-deal-orders',
        component: () => import('../views/admin/OrdersView.vue'),
        meta: { title: '推广订单', admin: true },
      },
      {
        path: 'rss',
        name: 'admin-rss',
        component: () => import('../views/admin/RssView.vue'),
        meta: { title: 'RSS 配置', admin: true },
      },
      {
        path: 'system',
        name: 'admin-system',
        component: () => import('../views/admin/SystemView.vue'),
        meta: { title: '系统状态', admin: true },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, saved) {
    if (saved) return saved
    return { top: 0 }
  },
})

// 管理端鉴权由 AdminLayout 的令牌门负责，这里不做重定向，避免自跳循环
router.beforeEach(() => true)

router.afterEach((to) => {
  const title = to.meta?.title
  document.title = title && title !== '情报台' ? `${title} · 情报台` : '情报台'
  reportPageView(to.path)
})

export default router
