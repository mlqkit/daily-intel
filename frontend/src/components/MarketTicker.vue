<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { api } from '../api'

const quotes = ref([])
const failed = ref(false)
let timer = null

const fmt = (v) => {
  if (v === null || v === undefined) return '—'
  return Number(v).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const arrow = (pct) => (pct > 0 ? '▲' : pct < 0 ? '▼' : '·')
const tone = (pct) => (pct > 0 ? 'up' : pct < 0 ? 'down' : '')

async function load() {
  try {
    quotes.value = await api.quotes()
    failed.value = false
  } catch {
    failed.value = true
  }
}

onMounted(() => {
  load()
  timer = setInterval(load, 60_000)
})
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <div class="ticker" role="region" aria-label="实时行情">
    <div class="shell ticker-inner">
      <span class="label">行情</span>
      <ul v-if="quotes.length" class="list">
        <li v-for="q in quotes" :key="q.symbol" class="item">
          <span class="name">{{ q.name }}</span>
          <span class="num price">{{ fmt(q.price) }}</span>
          <span class="num pct" :class="tone(q.change_pct)">
            {{ arrow(q.change_pct) }} {{ Math.abs(q.change_pct).toFixed(2) }}%
          </span>
          <span class="unit">{{ q.unit }}</span>
        </li>
      </ul>
      <span v-else class="placeholder">{{ failed ? '行情暂不可用' : '正在读取行情…' }}</span>
    </div>
  </div>
</template>

<style scoped>
.ticker {
  background: var(--ink);
  color: var(--on-ink);
  font-size: 13px;
  overflow: hidden;
}

.ticker-inner {
  display: flex;
  align-items: center;
  gap: 18px;
  height: 38px;
}

.label {
  font-family: var(--font-display);
  font-size: 12px;
  letter-spacing: 0.3em;
  color: var(--on-ink-muted);
  flex: none;
}

.list {
  display: flex;
  align-items: center;
  gap: 26px;
  margin: 0;
  padding: 0;
  list-style: none;
  overflow-x: auto;
  scrollbar-width: none;
}

.list::-webkit-scrollbar {
  display: none;
}

.item {
  display: flex;
  align-items: baseline;
  gap: 8px;
  white-space: nowrap;
  flex: none;
}

.name {
  color: var(--on-ink-strong);
}

.price {
  color: var(--on-ink-strong);
  font-size: 14px;
}

.pct {
  font-size: 12px;
}

.pct.up {
  color: var(--on-ink-up);
}

.pct.down {
  color: var(--on-ink-down);
}

.unit {
  color: var(--on-ink-muted);
  font-size: 11px;
}

.placeholder {
  color: var(--on-ink-muted);
  font-size: 12px;
  letter-spacing: 0.06em;
}

@media (max-width: 640px) {
  .unit {
    display: none;
  }
  .list {
    gap: 18px;
  }
}
</style>
