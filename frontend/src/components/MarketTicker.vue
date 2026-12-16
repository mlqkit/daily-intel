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
      <div class="list-wrap">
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
  </div>
</template>

<style scoped>
.ticker {
  background: linear-gradient(90deg, var(--flash-tint), var(--paper-2) 72%);
  border-bottom: 1px solid var(--line);
  color: var(--ink-2);
  font-size: var(--text-sm);
  overflow: hidden;
}

.ticker-inner {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  height: 40px;
}

.label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px var(--space-2);
  border-radius: 999px;
  background: var(--flash);
  font-family: var(--font-body);
  font-size: var(--text-xs);
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--paper-2);
  flex: none;
}

.label::before {
  content: '';
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--paper-2);
  flex: none;
}

.list-wrap {
  flex: 1;
  min-width: 0;
  mask-image: linear-gradient(90deg, transparent, #000 var(--space-4), #000 calc(100% - var(--space-4)), transparent);
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 var(--space-4), #000 calc(100% - var(--space-4)), transparent);
}

.list {
  display: flex;
  align-items: center;
  gap: var(--space-5);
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
  gap: var(--space-2);
  white-space: nowrap;
  flex: none;
}

.name {
  color: var(--ink-2);
}

.price {
  color: var(--ink);
  font-size: var(--text-base);
}

.pct {
  font-size: var(--text-xs);
}

.pct.up {
  color: var(--up);
}

.pct.down {
  color: var(--down);
}

.unit {
  color: var(--ink-3);
  font-size: var(--text-xs);
}

.placeholder {
  color: var(--ink-3);
  font-size: var(--text-xs);
  letter-spacing: 0.06em;
}

@media (max-width: 560px) {
  .unit {
    display: none;
  }
  .list {
    gap: var(--space-4);
  }
}
</style>
