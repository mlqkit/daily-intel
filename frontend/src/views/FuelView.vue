<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { dateTime, money } from '../utils/format'
import StateBlock from '../components/StateBlock.vue'

const local = reactive({ loading: true, error: '', data: null })
const all = reactive({ loading: true, error: '', items: [] })
const sortKey = ref('p92')
const keyword = ref('')

const GRADE_COLUMNS = [
  { key: 'p92', label: '92# 汽油' },
  { key: 'p95', label: '95# 汽油' },
  { key: 'p98', label: '98# 汽油' },
  { key: 'p0', label: '0# 柴油' },
]

const rows = computed(() => {
  let list = [...all.items]
  const kw = keyword.value.trim()
  if (kw) list = list.filter((r) => r.province.includes(kw))
  list.sort((a, b) => {
    const av = a[sortKey.value] ?? -1
    const bv = b[sortKey.value] ?? -1
    return bv - av
  })
  return list
})

const SOURCE_LABELS = { xzso: '今日油价网', qiyoujiage: '汽油价格网' }

const sourceLabel = computed(
  () => SOURCE_LABELS[local.data?.prices?.source] || '公开油价数据'
)

const latestUpdated = computed(() => {
  const times = all.items
    .map((r) => r.updated_at)
    .filter(Boolean)
    .map((v) => new Date(String(v).replace(' ', 'T')).getTime())
    .filter((v) => !Number.isNaN(v))
  if (!times.length) return ''
  return dateTime(new Date(Math.max(...times)))
})

const localGrade = computed(() => {
  const p = local.data?.prices
  if (!p) return []
  return GRADE_COLUMNS.map((c) => ({
    ...c,
    value: p[c.key],
    diff: local.data.national_avg?.[c.key]
      ? p[c.key] - local.data.national_avg[c.key]
      : null,
  }))
})

function rankOf(key) {
  const sorted = [...all.items]
    .filter((r) => r[key] !== null)
    .sort((a, b) => b[key] - a[key])
  const idx = sorted.findIndex((r) => r.province === local.data?.province)
  return idx >= 0 ? idx + 1 : null
}

async function loadLocal() {
  local.loading = true
  local.error = ''
  try {
    local.data = await api.fuelLocal()
  } catch (e) {
    local.error = e.message
  } finally {
    local.loading = false
  }
}

async function loadAll() {
  all.loading = true
  all.error = ''
  try {
    all.items = await api.fuelAll()
  } catch (e) {
    all.error = e.message
  } finally {
    all.loading = false
  }
}

onMounted(() => {
  loadLocal()
  loadAll()
})
</script>

<template>
  <div class="shell page">
    <header class="page-head">
      <p class="kicker">各地油价</p>
      <h1>今日成品油价</h1>
      <p class="lede">
        按你的网络位置自动匹配所在省份，展示 92#、95#、98# 汽油与 0# 柴油最高零售价。
      </p>
    </header>

    <!-- 本地油价 -->
    <StateBlock
      :loading="local.loading"
      :error="local.error"
      :empty="!local.data?.prices"
      empty-text="油价正在采集"
      :rows="4"
      @retry="loadLocal"
    >
      <section v-if="local.data" class="local-card" aria-labelledby="local-title">
        <div class="local-head">
          <div class="place">
            <h2 id="local-title">
              <span class="pin" aria-hidden="true"></span>
              {{ local.data.province }}
              <span v-if="local.data.city" class="city">{{ local.data.city }}</span>
            </h2>
            <p class="source">
              {{ local.data.detected ? '根据你的 IP 自动定位' : '未能识别地区，显示默认省份' }}
              · 数据源 {{ sourceLabel }}
              <template v-if="local.data.prices.updated_at">
                · 数据更新于 {{ dateTime(local.data.prices.updated_at) }}
              </template>
            </p>
          </div>

          <button type="button" class="refresh" :disabled="local.loading" @click="loadLocal">
            {{ local.loading ? '刷新中…' : '重新定位' }}
          </button>
        </div>

        <div class="grade-grid">
          <div v-for="g in localGrade" :key="g.key" class="grade-cell">
            <span class="grade-name">{{ g.label }}</span>
            <span class="num grade-value">{{ money(g.value) }}</span>
            <span class="grade-unit">元/升</span>
            <span
              v-if="g.diff !== null"
              class="num grade-diff"
              :class="g.diff > 0 ? 'up' : g.diff < 0 ? 'down' : ''"
            >
              {{ g.diff > 0 ? '高于' : g.diff < 0 ? '低于' : '持平' }}全国均价
              {{ g.diff !== 0 ? money(Math.abs(g.diff)) : '' }}
            </span>
            <span class="grade-rank num">
              全国第 {{ rankOf(g.key) ?? '—' }} 高
            </span>
          </div>
        </div>

        <p v-if="local.data.prices.adjust_note" class="adjust-note">
          <span class="note-tag">调价提示</span>
          {{ local.data.prices.adjust_note }}
        </p>
      </section>
    </StateBlock>

    <!-- 全国表 -->
    <section class="table-section" aria-labelledby="all-title">
      <div class="section-head">
        <h2 id="all-title">全国 31 省油价对照</h2>
        <span class="sub">
          单位：元/升<template v-if="latestUpdated"> · 数据更新于 {{ latestUpdated }}</template>
        </span>
        <form class="filter" role="search" @submit.prevent>
          <input v-model="keyword" type="search" placeholder="筛选省份" aria-label="筛选省份" />
        </form>
      </div>

      <StateBlock
        :loading="all.loading"
        :error="all.error"
        :empty="!rows.length"
        empty-text="没有匹配的省份"
        :rows="8"
        @retry="loadAll"
      >
        <div class="table-wrap-outer">
          <div class="table-wrap">
            <table class="fuel-table">
            <thead>
              <tr>
                <th scope="col" class="province-col">省份</th>
                <th
                  v-for="c in GRADE_COLUMNS"
                  :key="c.key"
                  scope="col"
                  :class="{ sorted: sortKey === c.key }"
                >
                  <button type="button" class="sort-btn" @click="sortKey = c.key">
                    {{ c.label }}
                    <span class="sort-mark" aria-hidden="true">{{
                      sortKey === c.key ? '↓' : ''
                    }}</span>
                  </button>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="r in rows"
                :key="r.province"
                :class="{ me: r.province === local.data?.province }"
              >
                <th scope="row" class="province">
                  {{ r.province }}
                  <span v-if="r.province === local.data?.province" class="me-tag">你的位置</span>
                </th>
                <td v-for="c in GRADE_COLUMNS" :key="c.key" class="num">
                  {{ r[c.key] !== null ? money(r[c.key]) : '—' }}
                </td>
              </tr>
            </tbody>
            </table>
          </div>
        </div>

        <p class="table-note">
          数据为各省最高零售指导价，实际加油站价格可能因促销、民营站等因素浮动。
          <span v-if="local.data?.prices?.adjust_note">{{ local.data.prices.adjust_note }}</span>
        </p>
      </StateBlock>
    </section>
  </div>
</template>

<style scoped>
.page {
  padding-top: var(--space-6);
}

.page-head {
  border-bottom: 3px solid var(--oil);
  padding-bottom: var(--space-4);
  margin-bottom: var(--space-6);
}

.page-head .kicker {
  color: var(--oil);
}

.page-head .lede {
  max-width: 56ch;
}

.local-card {
  background: var(--paper-2);
  border: 1px solid var(--line);
  padding: var(--space-5) var(--space-6);
}

.local-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-5);
  margin-bottom: var(--space-5);
}

.place h2 {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  letter-spacing: 0.05em;
}

.pin {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--oil);
  flex: none;
}

.city {
  font-size: var(--text-base);
  font-weight: 400;
  color: var(--ink-3);
  letter-spacing: 0;
}

.source {
  margin: var(--space-2) 0 0 var(--space-4);
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.refresh {
  flex: none;
  padding: var(--space-2) var(--space-4);
  border: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  border-radius: var(--radius);
  font-size: var(--text-sm);
  cursor: pointer;
}

.refresh:hover:not(:disabled) {
  background: var(--ink);
  color: var(--paper-2);
}

.refresh:disabled {
  opacity: 0.5;
  cursor: default;
}

.grade-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1px;
  background: var(--line);
  border: 1px solid var(--line);
}

.grade-cell {
  background: var(--paper-2);
  padding: var(--space-4) var(--space-4);
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.grade-name {
  font-size: var(--text-sm);
  color: var(--ink-3);
  letter-spacing: 0.04em;
}

.grade-value {
  font-family: var(--font-display);
  font-size: var(--text-3xl);
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.grade-unit {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.grade-diff {
  margin-top: var(--space-2);
  font-size: var(--text-xs);
}

.grade-diff.up {
  color: var(--up);
}

.grade-diff.down {
  color: var(--down);
}

.grade-rank {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.adjust-note {
  margin: var(--space-4) 0 0;
  padding: var(--space-3) var(--space-4);
  background: var(--tint-info);
  font-size: var(--text-sm);
  line-height: 1.7;
  color: var(--ink-2);
}

.note-tag {
  display: inline-block;
  margin-right: var(--space-2);
  padding: 1px var(--space-2);
  background: var(--oil);
  color: var(--on-ink-strong);
  font-size: var(--text-xs);
  border-radius: var(--radius-sm);
  letter-spacing: 0.04em;
}

/* 表格 */
.table-section {
  margin-top: var(--space-7);
}

.filter input {
  width: 160px;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--paper-2);
  font-size: var(--text-sm);
  color: var(--ink);
}

.filter {
  margin-left: auto;
}

/* 包装一层供绝对定位渐变提示使用 */
.table-wrap-outer {
  position: relative;
  border-top: 1px solid var(--line);
}

.table-wrap {
  overflow-x: auto;
}

/* 左右两侧渐变提示阴影：表被裁切时提示可滑 */
.table-wrap-outer::before,
.table-wrap-outer::after {
  content: '';
  position: absolute;
  top: 0;
  bottom: 0;
  width: var(--space-4);
  pointer-events: none;
  z-index: 2;
}

.table-wrap-outer::before {
  left: 0;
  background: linear-gradient(90deg, var(--paper) 0%, transparent 100%);
}

.table-wrap-outer::after {
  right: 0;
  background: linear-gradient(270deg, var(--paper) 0%, transparent 100%);
}

.fuel-table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--text-base);
  min-width: 560px;
}

.fuel-table thead th {
  position: sticky;
  top: 0;
  background: var(--paper);
  text-align: right;
  font-weight: 500;
  font-size: var(--text-xs);
  color: var(--ink-3);
  letter-spacing: 0.04em;
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--line);
  white-space: nowrap;
}

.province-col {
  text-align: left !important;
  width: 26%;
}

.sort-btn {
  border: 0;
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
  padding: 0;
  letter-spacing: inherit;
}

.sorted .sort-btn {
  color: var(--ink);
  font-weight: 600;
}

.sort-mark {
  color: var(--oil);
}

.fuel-table tbody th,
.fuel-table tbody td {
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--line-soft);
  text-align: right;
  font-weight: 400;
}

.fuel-table tbody th {
  text-align: left;
  font-size: var(--text-base);
  color: var(--ink);
}

.fuel-table tbody tr:hover {
  background: rgba(255, 255, 255, 0.55);
}

.fuel-table tbody tr.me {
  background: var(--tint-info);
}

.fuel-table tbody tr.me th {
  font-weight: 600;
}

.me-tag {
  margin-left: var(--space-2);
  padding: 1px var(--space-2);
  background: var(--oil);
  color: var(--on-ink-strong);
  font-size: var(--text-xs);
  border-radius: var(--radius-sm);
  letter-spacing: 0.03em;
  vertical-align: 1px;
}

.table-note {
  margin: var(--space-4) 0 0;
  font-size: var(--text-xs);
  line-height: 1.7;
  color: var(--ink-4);
}

@media (max-width: 840px) {
  .grade-grid {
    grid-template-columns: 1fr 1fr;
  }
  .local-head {
    flex-direction: column;
  }
}

@media (max-width: 560px) {
  .grade-value {
    font-size: var(--text-2xl);
  }
  .local-card {
    padding: var(--space-4);
  }
  .table-section .section-head {
    flex-wrap: wrap;
  }
  .filter {
    margin-left: 0;
    width: 100%;
  }
  .filter input {
    width: 100%;
  }
}
</style>
