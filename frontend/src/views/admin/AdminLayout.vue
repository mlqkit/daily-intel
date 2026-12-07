<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowLeft,
  Clock,
  Connection,
  DataLine,
  HomeFilled,
  Lock,
  Monitor,
  SwitchButton,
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

const nav = [
  { name: 'admin-dashboard', label: '流量总览', hint: '访问量 · 来源 · 地区', icon: DataLine },
  { name: 'admin-rss', label: 'RSS 配置', hint: '订阅源 · 手动抓取', icon: Connection },
  { name: 'admin-system', label: '系统状态', hint: '数据量 · 时区 · 采集', icon: Monitor },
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
          <i>编辑部后台</i>
        </div>
      </div>

      <p class="side-label">工作台</p>

      <nav class="side-nav" aria-label="管理端导航">
        <RouterLink
          v-for="item in nav"
          :key="item.name"
          :to="{ name: item.name }"
          class="side-link"
          :class="{ on: route.name === item.name }"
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
      </nav>

      <div class="side-meta">
        <span class="meta-label">当前会话</span>
        <span class="meta-line">
          <i class="dot" aria-hidden="true" />
          已认证 · 令牌存于本机
        </span>
      </div>

      <div class="side-foot">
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
  padding: 60px 20px;
  background: var(--admin-bg);
}

.gate-card {
  width: 100%;
  max-width: 440px;
  background: var(--admin-surface);
  border: 1px solid var(--line);
  border-top: 3px solid var(--ink);
  padding: 30px 32px 32px;
}

.gate-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding-bottom: 18px;
  margin-bottom: 22px;
  border-bottom: 1px solid var(--line);
}

.gate-brand img {
  width: 40px;
  height: 40px;
  object-fit: cover;
  border-radius: 2px;
  flex: none;
}

.gate-brand b {
  display: block;
  font-family: var(--font-display);
  font-size: 17px;
  letter-spacing: 0.16em;
}

.gate-brand i {
  font-style: normal;
  font-size: 10.5px;
  color: var(--ink-4);
  letter-spacing: 0.2em;
}

.gate-card h1 {
  margin: 0 0 10px;
  font-family: var(--font-display);
  font-size: 26px;
  letter-spacing: 0.05em;
}

.desc {
  margin: 0 0 22px;
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--ink-3);
}

.desc code {
  font-family: var(--font-num);
  background: var(--admin-subtle);
  padding: 1px 5px;
  border-radius: 2px;
  font-size: 11.5px;
}

.gate-form {
  display: flex;
  gap: 10px;
}

.gate-form :deep(.el-input) {
  flex: 1;
}

.gate-form :deep(.el-button) {
  flex: none;
  padding: 0 20px;
}

.err {
  margin: 12px 0 0;
  font-size: 12.5px;
  color: var(--up);
}

.back {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 22px;
  font-size: 12.5px;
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
/* 管理端是桌面工作台，不做响应式：窄屏保持桌面布局并横向滚动 */
.admin {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  min-height: 100vh;
  min-width: 1120px;
  background: var(--admin-bg);
}

.side {
  background: var(--admin-bg);
  color: var(--ink-2);
  padding: 20px 14px 18px;
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 0;
  height: 100vh;
  border-right: 1px solid var(--line);
}

.side-head {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 2px 8px 20px;
  border-bottom: 1px solid var(--line);
  margin-bottom: 22px;
}

.side-head .mark {
  width: 36px;
  height: 36px;
  display: block;
  object-fit: cover;
  border-radius: 2px;
  flex: none;
}

.side-title b {
  display: block;
  color: var(--ink);
  font-family: var(--font-display);
  font-size: 17px;
  line-height: 1.2;
  letter-spacing: 0.14em;
}

.side-title i {
  font-style: normal;
  font-size: 10.5px;
  color: var(--ink-4);
  letter-spacing: 0.16em;
}

.side-label {
  margin: 0 8px 8px;
  font-family: var(--font-display);
  font-size: 10.5px;
  color: var(--ink-4);
  letter-spacing: 0.3em;
}

.side-nav {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.side-link {
  position: relative;
  display: grid;
  grid-template-columns: 32px minmax(0, 1fr);
  align-items: center;
  gap: 11px;
  padding: 9px 10px 9px 12px;
  border-radius: 2px;
  transition: background 0.18s;
}

.side-link::before {
  content: '';
  position: absolute;
  left: 0;
  top: 9px;
  bottom: 9px;
  width: 2px;
  background: transparent;
  transition: background 0.18s;
}

.side-link:hover {
  background: var(--admin-hover);
}

.side-link.on {
  background: var(--admin-active);
}

.side-link.on::before {
  background: var(--gold);
}

.side :focus-visible {
  outline-color: var(--gold);
}

.side-ico {
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--admin-bg);
  color: var(--ink-4);
  transition: color 0.18s, border-color 0.18s;
}

.side-ico svg {
  width: 15px;
  height: 15px;
}

.side-link:hover .side-ico {
  color: var(--ink-3);
}

.side-link.on .side-ico {
  color: var(--ink);
  border-color: var(--ink-4);
}

.side-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.side-text .label {
  font-size: 13.5px;
  line-height: 1.45;
  color: var(--ink-2);
  letter-spacing: 0.04em;
}

.side-text .hint {
  font-size: 11px;
  line-height: 1.5;
  color: var(--ink-4);
  letter-spacing: 0.03em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.side-link.on .label {
  color: var(--ink);
  font-weight: 600;
}

/* 会话信息 */
.side-meta {
  margin-top: 24px;
  padding: 14px 12px;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--admin-subtle);
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.meta-label {
  font-family: var(--font-display);
  font-size: 10.5px;
  color: var(--ink-4);
  letter-spacing: 0.24em;
}

.meta-line {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 11.5px;
  color: var(--ink-2);
  letter-spacing: 0.02em;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--down);
  box-shadow: 0 0 0 3px rgba(31, 107, 74, 0.12);
  flex: none;
}

.side-foot {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-top: 14px;
  border-top: 1px solid var(--line);
}

.side-action {
  display: flex;
  align-items: center;
  gap: 9px;
  text-align: left;
  padding: 8px 12px;
  background: transparent;
  border: 0;
  color: var(--ink-3);
  font-size: 12px;
  cursor: pointer;
  border-radius: 2px;
  transition: background 0.18s, color 0.18s;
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
  top: 0;
  z-index: 20;
  height: 52px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 0 36px;
  background: var(--admin-bg);
  border-bottom: 1px solid var(--line);
}

.crumb {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 12px;
  letter-spacing: 0.05em;
  color: var(--ink-4);
}

.crumb .sep {
  color: var(--line);
}

.crumb .cur {
  color: var(--ink);
  font-weight: 500;
}

.clock {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 11.5px;
  color: var(--ink-3);
  letter-spacing: 0.03em;
}

.clock svg {
  width: 13px;
  height: 13px;
  color: var(--ink-4);
}

.content {
  padding: 30px 36px 64px;
  min-width: 0;
}
</style>
