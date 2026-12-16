<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const drawer = ref(false)
const drawerOpen = ref(false)
const today = ref('')
const masthead = ref(null)
let closeTimer = null
let sizeObserver = null

const nav = [
  { name: 'flash', label: '情报快讯', desc: '7×24 财经快讯', to: '/flash' },
  { name: 'deals', label: '羊毛福利', desc: '全网折扣优惠', to: '/deals' },
  { name: 'gold', label: '今日黄金', desc: '国际与国内金价', to: '/gold' },
  { name: 'fuel', label: '各地油价', desc: '按地区查看', to: '/fuel' },
]

function lockScroll(lock) {
  document.body.style.overflow = lock ? 'hidden' : ''
}

function openDrawer() {
  clearTimeout(closeTimer)
  drawer.value = true
  setTimeout(() => {
    drawerOpen.value = true
  }, 16)
}

function close() {
  drawerOpen.value = false
  closeTimer = setTimeout(() => {
    drawer.value = false
  }, 260)
}

function onKey(e) {
  if (e.key === 'Escape' && drawer.value) close()
}

watch(drawer, (v) => lockScroll(v))

onMounted(() => {
  const d = new Date()
  const week = ['日', '一', '二', '三', '四', '五', '六'][d.getDay()]
  today.value = `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 星期${week}`
  window.addEventListener('keydown', onKey)

  // 供吸顶的筛选栏等元素计算 top 偏移
  sizeObserver = new ResizeObserver(() => {
    document.documentElement.style.setProperty('--masthead-h', `${masthead.value.offsetHeight}px`)
  })
  sizeObserver.observe(masthead.value)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKey)
  lockScroll(false)
  sizeObserver?.disconnect()
  document.documentElement.style.removeProperty('--masthead-h')
})
</script>

<template>
  <header ref="masthead" class="masthead">
    <span class="ribbon" aria-hidden="true"></span>
    <div class="shell">
      <div class="top">
        <RouterLink to="/" class="brand" aria-label="情报台首页">
          <img
            class="mark"
            src="/brand/mark-square-128.png"
            alt=""
            width="44"
            height="44"
            aria-hidden="true"
          />
          <span class="wordmark">
            <b>情报台</b>
            <i>每日快讯 · 行情 · 福利</i>
          </span>
        </RouterLink>

        <span class="date">{{ today }}</span>

        <button
          class="burger"
          type="button"
          :aria-expanded="drawer"
          aria-controls="mobile-drawer"
          aria-label="打开菜单"
          @click="openDrawer"
        >
          <span></span><span></span><span></span>
        </button>
      </div>

      <!-- 桌面端横向导航 -->
      <nav class="nav" aria-label="主导航">
        <RouterLink
          v-for="item in nav"
          :key="item.name"
          :to="item.to"
          class="nav-link"
          :class="{ active: route.name === item.name }"
        >
          {{ item.label }}
        </RouterLink>
      </nav>
    </div>
  </header>

  <!-- 移动端右侧抽屉 -->
  <Teleport to="body">
    <template v-if="drawer">
      <div class="scrim" :class="{ 'is-open': drawerOpen }" @click="close" />

      <aside
        id="mobile-drawer"
        class="drawer"
        :class="{ 'is-open': drawerOpen }"
        role="dialog"
        aria-modal="true"
        aria-label="站点导航"
      >
        <div class="drawer-head">
          <span class="drawer-title">导航</span>
          <button type="button" class="drawer-close" aria-label="关闭菜单" @click="close">
            <span></span><span></span>
          </button>
        </div>

        <nav class="drawer-nav">
          <RouterLink
            v-for="item in nav"
            :key="item.name"
            :to="item.to"
            class="drawer-link"
            :class="{ active: route.name === item.name }"
            @click="close"
          >
            <span class="drawer-label">{{ item.label }}</span>
            <span class="drawer-desc">{{ item.desc }}</span>
          </RouterLink>
        </nav>

        <div class="drawer-foot">
          <RouterLink to="/" class="drawer-home" @click="close">回到首页</RouterLink>
          <p class="drawer-date">{{ today }}</p>
        </div>
      </aside>
    </template>
  </Teleport>
</template>

<style scoped>
.masthead {
  position: sticky;
  top: 0;
  z-index: 100;
  background: var(--paper-2);
  border-bottom: 1px solid var(--line);
}

.ribbon {
  display: block;
  height: 4px;
  background: var(--ribbon);
}

.top {
  display: flex;
  align-items: center;
  gap: var(--space-5);
  padding: var(--space-4) 0 var(--space-3);
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.mark {
  width: 44px;
  height: 44px;
  flex: none;
  display: block;
  object-fit: cover;
  border-radius: var(--radius);
  background: var(--brand-bg);
}

.wordmark {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.wordmark b {
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  font-weight: 700;
  letter-spacing: 0.14em;
}

.wordmark i {
  font-style: normal;
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.16em;
}

.date {
  margin-left: auto;
  font-size: var(--text-sm);
  color: var(--ink-3);
  letter-spacing: 0.04em;
}

.nav {
  display: flex;
  gap: var(--space-1);
  border-top: 1px solid var(--line-soft);
}

.nav-link {
  position: relative;
  padding: var(--space-3) var(--space-4) var(--space-3) 0;
  margin-right: var(--space-3);
  font-size: var(--text-md);
  color: var(--ink-3);
  letter-spacing: 0.04em;
  transition: color 0.15s;
}

.nav-link:hover {
  color: var(--ink);
}

.nav-link.active {
  color: var(--ink);
  font-weight: 600;
}

.nav-link.active::after {
  content: '';
  position: absolute;
  left: 0;
  right: var(--space-3);
  bottom: -1px;
  height: 2px;
  background: var(--flash);
}

.burger {
  display: none;
  margin-left: auto;
  width: 40px;
  height: 36px;
  border: 1px solid var(--line);
  background: transparent;
  border-radius: var(--radius);
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 5px;
  padding: 0;
  cursor: pointer;
}

.burger span {
  display: block;
  width: 17px;
  height: 1.5px;
  background: var(--ink);
}

/* ---------- 抽屉 ---------- */
.scrim {
  position: fixed;
  inset: 0;
  background: rgba(17, 51, 43, 0.4);
  z-index: 900;
}

.drawer {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  width: min(78vw, 300px);
  background: var(--paper-2);
  color: var(--ink);
  z-index: 901;
  display: flex;
  flex-direction: column;
  box-shadow: -8px 0 28px rgba(17, 51, 43, 0.14);
  padding: 0 0 env(safe-area-inset-bottom, 0);
}

.drawer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-4) var(--space-5) var(--space-3);
  border-bottom: 1px solid var(--line);
}

.drawer-title {
  font-family: var(--font-display);
  font-size: var(--text-base);
  letter-spacing: 0.28em;
  color: var(--ink-4);
}

.drawer-close {
  position: relative;
  width: 32px;
  height: 32px;
  border: 1px solid var(--line);
  background: transparent;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: border-color 0.15s;
}

.drawer-close:hover {
  border-color: var(--ink-3);
}

.drawer-close > span {
  position: absolute;
  left: 50%;
  top: 50%;
  width: 13px;
  height: 1.5px;
  margin: 0;
  background: var(--ink);
  border-radius: 0;
}

.drawer-close > span:first-child {
  transform: translate(-50%, -50%) rotate(45deg);
}

.drawer-close > span:last-child {
  transform: translate(-50%, -50%) rotate(-45deg);
}

.drawer-nav {
  display: flex;
  flex-direction: column;
  padding: var(--space-2) 0;
  overflow-y: auto;
}

.drawer-link {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: var(--space-3) var(--space-5);
  transition: background 0.15s;
}

.drawer-link:hover {
  background: var(--paper);
}

.drawer-link.active {
  background: var(--paper);
}

.drawer-label {
  font-size: var(--text-md);
  color: var(--ink-2);
}

.drawer-link.active .drawer-label {
  color: var(--ink);
  font-weight: 600;
}

.drawer-link.active .drawer-label::after {
  content: '';
  display: inline-block;
  width: 5px;
  height: 5px;
  margin-left: var(--space-2);
  vertical-align: 4px;
  border-radius: 50%;
  background: var(--gold);
}

.drawer-desc {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.03em;
}

.drawer-foot {
  margin-top: auto;
  padding: var(--space-4) var(--space-5) calc(var(--space-5) + env(safe-area-inset-bottom, 0));
  border-top: 1px solid var(--line);
}

.drawer-home {
  display: inline-block;
  font-size: var(--text-sm);
  color: var(--ink-3);
  border-bottom: 1px solid var(--line);
  padding-bottom: 1px;
  transition: color 0.15s;
}

.drawer-home:hover {
  color: var(--ink);
}

.drawer-date {
  margin: var(--space-3) 0 0;
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.04em;
}

/* 抽屉定位不依赖任何动画：背景标签页会暂停 CSS 动画/过渡，
   若把位置交给 transform 动画，抽屉会卡在视口外。这里只让遮罩淡入。 */
.scrim.is-open {
  animation: scrim-in 0.22s ease;
}

@keyframes scrim-in {
  from {
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .scrim.is-open {
    animation: none;
  }
}

@media (max-width: 840px) {
  .date {
    display: none;
  }
  .burger {
    display: flex;
  }
  .nav {
    display: none;
  }
  .wordmark b {
    font-size: var(--text-2xl);
  }
}

@media (min-width: 841px) {
  .drawer,
  .scrim {
    display: none;
  }
}
</style>
