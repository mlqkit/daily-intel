<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowLeft,
  Clock,
  Connection,
  DataLine,
  Goods,
  HomeFilled,
  Lock,
  Monitor,
  SwitchButton,
  Tickets,
  TrendCharts,
} from '@element-plus/icons-vue'
import { adminApi, getToken, setToken } from '../../api/admin'

const router = useRouter()
const route = useRoute()

const token = ref(getToken())
const input = ref('')
const error = ref('')
const checking = ref(false)
const now = ref('')

const authed = computed(() => Boolean(token.value))

const navGroups = [
  {
    label: '运营',
    items: [
      {
        name: 'admin-dashboard',
        label: '流量总览',
        hint: '访问量 · 来源 · 地区',
        icon: DataLine,
        tone: 'tone-flash',
      },
      {
        name: 'admin-deals',
        label: '羊毛管理',
        hint: '优惠 · 白嫖 · 标签',
        icon: Goods,
        tone: 'tone-deal',
      },
      {
        name: 'admin-deal-stats',
        label: '点击统计',
        hint: '各平台点击 · 人数',
        icon: TrendCharts,
        tone: 'tone-deal',
      },
      {
        name: 'admin-deal-orders',
        label: '推广订单',
        hint: 'GMV · 佣金 · 状态',
        icon: Tickets,
        tone: 'tone-gold',
      },
    ],
  },
  {
    label: '采集与配置',
    items: [
      {
        name: 'admin-rss',
        label: 'RSS 配置',
        hint: '订阅源 · 手动抓取',
        icon: Connection,
        tone: 'tone-oil',
      },
      {
        name: 'admin-system',
        label: '系统状态',
        hint: '数据量 · 时区 · 采集',
        icon: Monitor,
        tone: 'tone-ink',
      },
    ],
  },
]

const pad = (n) => String(n).padStart(2, '0')

function tickClock() {
  const d = new Date()
  const week = ['日', '一', '二', '三', '四', '五', '六'][d.getDay()]
  now.value = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} 周${week} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

let clockTimer = null

async function submit() {
  const value = input.value.trim()
  if (!value) {
    error.value = '请输入管理令牌'
    return
  }
  checking.value = true
  error.value = ''
  setToken(value)
  try {
    await adminApi.health()
    token.value = value
    router.replace({ path: route.path, query: {} })
  } catch (e) {
    setToken('')
    token.value = ''
    error.value = e.status === 401 ? '令牌无效，请检查后重试' : e.message
  } finally {
    checking.value = false
  }
}

function logout() {
  setToken('')
  token.value = ''
  input.value = ''
}

onMounted(() => {
  document.body.classList.add('admin-console')
  tickClock()
  clockTimer = setInterval(tickClock, 30_000)
})

onUnmounted(() => {
  clearInterval(clockTimer)
  document.body.classList.remove('admin-console')
})
</script>

<template>
  <div v-if="!authed" class="gate">
    <div class="gate-card">
      <div class="gate-brand">
        <img
          src="/brand/mark-square-128.png"
          alt=""
          width="40"
          height="40"
          aria-hidden="true"
        />
        <div>
          <b>情报台</b>
          <i>管理端</i>
        </div>
      </div>

      <h1>输入管理令牌</h1>
      <p class="desc">
        令牌在后端 <code>.env</code> 的 <code>ADMIN_TOKEN</code> 中配置，仅保存在本机浏览器。
      </p>

      <form class="gate-form" @submit.prevent="submit">
        <el-input
          v-model="input"
          type="password"
          size="large"
          show-password
          placeholder="ADMIN_TOKEN"
          autocomplete="off"
          aria-label="管理令牌"
          :prefix-icon="Lock"
        />
        <el-button type="primary" size="large" native-type="submit" :loading="checking">
          {{ checking ? '校验中…' : '进入管理端' }}
        </el-button>
      </form>
      <p v-if="error" class="err" role="alert">{{ error }}</p>

      <RouterLink to="/" class="back">
        <ArrowLeft aria-hidden="true" />
        返回站点
      </RouterLink>
    </div>
  </div>

  <div v-else class="admin">
    <span class="ribbon" aria-hidden="true" />

    <aside class="side">
      <div class="side-head">
        <img
          class="mark"
          src="/brand/mark-square-128.png"
          alt=""
          width="36"
          height="36"
          aria-hidden="true"
        />
        <div class="side-title">
          <b>情报台</b>
          <i>管理端</i>
        </div>
      </div>

      <nav class="side-nav" aria-label="管理端导航">
        <template v-for="group in navGroups" :key="group.label">
          <p class="side-label">{{ group.label }}</p>
          <RouterLink
            v-for="item in group.items"
            :key="item.name"
            :to="{ name: item.name }"
            class="side-link"
            :class="[item.tone, { on: route.name === item.name }]"
            :aria-current="route.name === item.name ? 'page' : undefined"
          >
            <span class="side-ico">
              <component :is="item.icon" aria-hidden="true" />
            </span>
            <span class="side-text">
              <span class="label">{{ item.label }}</span>
              <span class="hint">{{ item.hint }}</span>
            </span>
          </RouterLink>
        </template>
      </nav>

      <div class="side-foot">
        <span class="side-session" role="status">
          <i class="dot" aria-hidden="true" />
          已认证 · 令牌存于本机
        </span>
        <RouterLink to="/" class="side-action">
          <HomeFilled aria-hidden="true" />
          查看站点
        </RouterLink>
        <button type="button" class="side-action" @click="logout">
          <SwitchButton aria-hidden="true" />
          退出登录
        </button>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <nav class="crumb" aria-label="面包屑">
          <span>管理端</span>
          <span class="sep" aria-hidden="true">/</span>
          <span class="cur">{{ route.meta?.title || '工作台' }}</span>
        </nav>
        <span class="clock">
          <Clock aria-hidden="true" />
          <span class="num">{{ now }}</span>
        </span>
      </header>

      <div class="content">
        <RouterView />
      </div>
    </div>
  </div>
</template>

<style scoped>
/* ---------- 令牌门 ---------- */
.gate {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: var(--space-6) var(--space-5);
}

.gate-card {
  position: relative;
  width: 100%;
  max-width: 432px;
  background: var(--admin-surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  padding: calc(var(--space-5) + 2px) var(--space-6) var(--space-6);
  overflow: hidden;
}

.gate-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: var(--ribbon);
}

.gate-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding-bottom: var(--space-4);
  margin-bottom: var(--space-5);
  border-bottom: 1px solid var(--line-soft);
}

.gate-brand img {
  width: 40px;
  height: 40px;
  object-fit: cover;
  border-radius: var(--radius-sm);
  flex: none;
}

.gate-brand b {
  display: block;
  font-family: var(--font-display);
  font-size: var(--text-lg);
  letter-spacing: 0.16em;
  color: var(--ink);
}

.gate-brand i {
  font-style: normal;
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.2em;
}

.gate-card h1 {
  margin: 0 0 var(--space-2);
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  letter-spacing: 0.05em;
  color: var(--ink);
}

.desc {
  margin: 0 0 var(--space-5);
  font-size: var(--text-sm);
  line-height: 1.75;
  color: var(--ink-3);
}

.desc code {
  font-family: var(--font-num);
  background: var(--admin-subtle);
  border: 1px solid var(--line-soft);
  padding: 1px 5px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
}

.gate-form {
  display: flex;
  gap: var(--space-2);
}

.gate-form :deep(.el-input) {
  flex: 1;
}

.gate-form :deep(.el-button) {
  flex: none;
  padding: 0 20px;
}

.err {
  margin: var(--space-3) 0 0;
  font-size: var(--text-sm);
  color: var(--up);
}

.back {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: var(--space-5);
  font-size: var(--text-sm);
  color: var(--ink-3);
  transition: color 0.15s;
}

.back svg {
  width: 13px;
  height: 13px;
}

.back:hover {
  color: var(--ink);
}

/* ---------- 布局 ---------- */
/* 管理端是桌面工作台，窄屏保持桌面布局并横向滚动；900px-1100px 收窄侧栏 */
.admin {
  display: grid;
  grid-template-columns: 236px minmax(0, 1fr);
  min-height: 100vh;
  min-width: 900px;
}

.ribbon {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: var(--ribbon);
  z-index: 60;
}

.side {
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 0;
  height: 100vh;
  padding: calc(var(--space-4) + 4px) var(--space-3) var(--space-4);
  background: var(--admin-rail);
  border-right: 1px solid var(--line);
  overflow-y: auto;
}

.side-head {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 2px var(--space-2) var(--space-4);
  border-bottom: 1px solid var(--line);
  margin-bottom: var(--space-4);
}

.side-head .mark {
  width: 36px;
  height: 36px;
  display: block;
  object-fit: cover;
  border-radius: var(--radius-sm);
  flex: none;
}

.side-title b {
  display: block;
  color: var(--ink);
  font-family: var(--font-display);
  font-size: var(--text-lg);
  line-height: 1.2;
  letter-spacing: 0.14em;
}

.side-title i {
  font-style: normal;
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.16em;
}

.side-nav {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.side-label {
  margin: var(--space-4) var(--space-2) var(--space-1);
  font-size: 11px;
  line-height: 1.4;
  color: var(--ink-4);
  letter-spacing: 0.18em;
}

.side-label:first-child {
  margin-top: 0;
}

.side-link {
  position: relative;
  display: grid;
  grid-template-columns: 20px minmax(0, 1fr);
  align-items: center;
  gap: 10px;
  padding: 8px 10px 8px 12px;
  border: 1px solid transparent;
  border-radius: var(--radius);
  color: inherit;
  transition: background 0.16s, border-color 0.16s, box-shadow 0.16s;
}

.side-link::before {
  content: '';
  position: absolute;
  left: -1px;
  top: 7px;
  bottom: 7px;
  width: 3px;
  border-radius: 2px;
  background: transparent;
  transition: background 0.16s;
}

.side-link:hover {
  background: rgba(255, 255, 255, 0.6);
}

.side-link.on {
  background: var(--admin-surface);
  border-color: var(--line);
  box-shadow: var(--shadow-sm);
}

.side-link.on::before {
  background: var(--tone, var(--flash));
}

.side :focus-visible {
  outline-color: var(--flash);
}

.side-ico {
  width: 20px;
  height: 20px;
  display: grid;
  place-items: center;
  color: var(--ink-4);
  transition: color 0.16s;
}

.side-ico svg {
  width: 16px;
  height: 16px;
}

.side-link:hover .side-ico {
  color: var(--ink-2);
}

.side-link.on .side-ico {
  color: var(--tone, var(--ink));
}

.side-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.side-text .label {
  font-size: var(--text-sm);
  line-height: 1.45;
  color: var(--ink-2);
  letter-spacing: 0.04em;
}

.side-text .hint {
  font-size: var(--text-xs);
  line-height: 1.5;
  color: var(--ink-4);
  letter-spacing: 0.02em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.side-link.on .label {
  color: var(--ink);
  font-weight: 600;
}

.side-foot {
  margin-top: auto;
  padding-top: var(--space-3);
  border-top: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.side-session {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: 2px 10px var(--space-2);
  font-size: var(--text-xs);
  line-height: 1.5;
  color: var(--ink-3);
  letter-spacing: 0.02em;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--down);
  box-shadow: 0 0 0 3px rgba(10, 122, 85, 0.14);
  flex: none;
}

.side-action {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  text-align: left;
  padding: 7px 10px;
  background: transparent;
  border: 0;
  color: var(--ink-3);
  font-size: var(--text-sm);
  cursor: pointer;
  border-radius: var(--radius);
  transition: background 0.16s, color 0.16s;
}

.side-action svg {
  width: 14px;
  height: 14px;
  flex: none;
}

.side-action:hover {
  color: var(--ink);
  background: var(--admin-hover);
}

/* ---------- 主区域 ---------- */
.main {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.topbar {
  position: sticky;
  top: 4px;
  z-index: 20;
  height: 52px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-5);
  padding: 0 var(--space-6);
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--line);
}

.crumb {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-sm);
  letter-spacing: 0.05em;
  color: var(--ink-4);
}

.crumb .sep {
  color: var(--line);
}

.crumb .cur {
  color: var(--ink);
  font-weight: 600;
}

.clock {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-sm);
  color: var(--ink-3);
  letter-spacing: 0.03em;
}

.clock svg {
  width: 13px;
  height: 13px;
  color: var(--ink-4);
}

.content {
  padding: var(--space-5) var(--space-6) var(--space-8);
  min-width: 0;
}

@media (max-width: 1100px) {
  .admin {
    grid-template-columns: 204px minmax(0, 1fr);
  }

  .content {
    padding: var(--space-4) var(--space-4) var(--space-7);
  }

  .topbar {
    padding: 0 var(--space-4);
  }
}
</style>
