<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { money, timeAgo } from '../utils/format'
import { reportDealClick } from '../utils/track'
import StateBlock from '../components/StateBlock.vue'
import { useInfiniteScroll } from '../composables/useInfiniteScroll'

const state = reactive({ loading: true, error: '', items: [], total: 0 })
const facets = reactive({ kinds: [], sources: [], categories: [], malls: [], tags: [] })
const page = ref(1)
const size = 24
const activeKind = ref('')
const activeCat = ref('')
const activeMall = ref('')
const activeTag = ref('')
const keyword = ref('')
const moreError = ref('')

const KIND_TABS = [
  { key: '', label: '全部' },
  { key: 'deal', label: '网购优惠' },
  { key: 'freebie', label: '白嫖资源' },
]

async function load(reset = false) {
  const target = reset ? 1 : page.value + 1
  state.loading = true
  state.error = ''
  moreError.value = ''
  try {
    const res = await api.deals({
      page: target,
      size,
      keyword: keyword.value.trim() || undefined,
      kind: activeKind.value || undefined,
      category: activeCat.value || undefined,
      mall: activeMall.value || undefined,
      tag: activeTag.value || undefined,
    })
    state.items = reset ? res.items : [...state.items, ...res.items]
    state.total = res.total
    page.value = target
  } catch (e) {
    if (reset || !state.items.length) state.error = e.message
    else moreError.value = e.message
  } finally {
    state.loading = false
  }
}

async function loadFacets() {
  try {
    const res = await api.dealFacets({ kind: activeKind.value || undefined })
    facets.kinds = res.kinds || []
    facets.sources = res.sources || []
    facets.categories = res.categories || []
    facets.malls = res.malls || []
    facets.tags = res.tags || []
  } catch {
    /* 分面失败不阻塞列表 */
  }
}

function pickKind(key) {
  activeKind.value = key
  activeCat.value = ''
  activeMall.value = ''
  activeTag.value = ''
  loadFacets()
  load(true)
}
function pickCat(name) {
  activeCat.value = activeCat.value === name ? '' : name
  load(true)
}
function pickMall(name) {
  activeMall.value = activeMall.value === name ? '' : name
  load(true)
}
function pickTag(name) {
  activeTag.value = activeTag.value === name ? '' : name
  load(true)
}
function search() {
  load(true)
}
function loadMore() {
  if (state.loading || state.items.length >= state.total) return
  load(false)
}

const footerEl = ref(null)
const canAutoLoad = computed(
  () => !state.loading && !state.error && !moreError.value && state.items.length < state.total,
)
useInfiniteScroll(footerEl, () => canAutoLoad.value, loadMore)

const filtersOpen = ref(false)
const activeFilterCount = computed(
  () => [activeKind.value, activeCat.value, activeMall.value, activeTag.value].filter(Boolean).length,
)
const activeFilterSummary = computed(() => {
  const parts = []
  if (activeKind.value) parts.push(KIND_TABS.find((t) => t.key === activeKind.value)?.label || activeKind.value)
  if (activeMall.value) parts.push(activeMall.value)
  if (activeCat.value) parts.push(activeCat.value)
  if (activeTag.value) parts.push(`#${activeTag.value}`)
  return parts.join(' · ')
})

function kindLabel(k) {
  return k === 'freebie' ? '白嫖' : '优惠'
}
function deadline(v) {
  if (!v) return ''
  const d = new Date(v)
  return `${d.getMonth() + 1}/${d.getDate()} 截止`
}
function finalPrice(item) {
  if (item.price === null || item.price === undefined) return null
  const price = Number(item.price)
  const coupon = Number(item.coupon_amount)
  if (!Number.isFinite(price) || !coupon || !Number.isFinite(coupon)) return null
  return Math.max(0, price - coupon)
}

onMounted(() => {
  load(true)
  loadFacets()
})
</script>

<template>
  <div class="shell page">
    <header class="page-head">
      <div class="titles">
        <p class="kicker">实时好价 · 白嫖资源</p>
        <h1>福利中心</h1>
        <p class="lede">全网优惠券线索与免费资源，价格与库存随时间变动，下单/领取前请以实际页面为准。</p>
      </div>

      <form class="search" role="search" @submit.prevent="search">
        <input v-model="keyword" type="search" placeholder="搜商品或资源，如 耳机 / 域名" aria-label="搜索福利" />
        <button type="submit">搜索</button>
      </form>
    </header>

    <div class="filter-bar">
      <div class="filter-head">
        <span class="filter-title">筛选条件</span>
        <span v-if="activeFilterCount" class="filter-count num">已选 {{ activeFilterCount }} 项</span>
        <span v-if="activeFilterCount && !filtersOpen" class="filter-summary">{{ activeFilterSummary }}</span>
        <button
          type="button"
          class="filter-toggle"
          :aria-expanded="filtersOpen"
          aria-controls="deal-filters"
          @click="filtersOpen = !filtersOpen"
        >
          {{ filtersOpen ? '收起筛选' : '展开筛选' }}
          <span class="filter-arrow" aria-hidden="true"></span>
        </button>
      </div>

      <div v-show="filtersOpen" id="deal-filters" class="filter-body">
        <div class="tabs" role="tablist" aria-label="类型">
          <button
            v-for="t in KIND_TABS"
            :key="t.key"
            type="button"
            role="tab"
            class="tab"
            :class="{ on: activeKind === t.key }"
            :aria-selected="activeKind === t.key"
            @click="pickKind(t.key)"
          >
            {{ t.label }}
          </button>
        </div>

        <div class="filters" role="group" aria-label="筛选">
          <div v-if="facets.malls.length" class="filter-row">
            <span class="filter-label">平台</span>
            <div class="chips">
              <button
                v-for="m in facets.malls.slice(0, 8)"
                :key="m.name"
                type="button"
                class="chip"
                :class="{ on: activeMall === m.name }"
                @click="pickMall(m.name)"
              >
                {{ m.name }}
              </button>
            </div>
          </div>
          <div v-if="facets.categories.length" class="filter-row">
            <span class="filter-label">分类</span>
            <div class="chips">
              <button
                v-for="c in facets.categories.slice(0, 12)"
                :key="c.name"
                type="button"
                class="chip"
                :class="{ on: activeCat === c.name }"
                @click="pickCat(c.name)"
              >
                {{ c.name }}
                <span class="chip-count num">{{ c.count }}</span>
              </button>
            </div>
          </div>
          <div v-if="facets.tags.length" class="filter-row">
            <span class="filter-label">标签</span>
            <div class="chips">
              <button
                v-for="t in facets.tags.slice(0, 12)"
                :key="t.name"
                type="button"
                class="chip tag-chip"
                :class="{ on: activeTag === t.name }"
                @click="pickTag(t.name)"
              >
                #{{ t.name }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <StateBlock
      :loading="state.loading && !state.items.length"
      :error="state.error"
      :empty="!state.items.length"
      empty-text="这个条件下没有福利"
      :rows="6"
      @retry="load(true)"
    >
      <ul class="grid">
        <li v-for="item in state.items" :key="item.id" class="deal-card">
          <a :href="item.url" target="_blank" rel="noopener noreferrer" class="card-link" @click="reportDealClick(item.id)">
            <div class="thumb" :class="[item.kind, { 'is-empty': !item.image }]">
              <img
                v-if="item.image"
                :src="item.image"
                :alt="item.title"
                loading="lazy"
                referrerpolicy="no-referrer"
              />
              <span v-else class="fallback">{{ item.kind === 'freebie' ? '嫖' : '惠' }}</span>
              <span class="badge" :class="item.kind">{{ kindLabel(item.kind) }}</span>
              <span v-if="item.mall" class="mall">{{ item.mall }}</span>
            </div>

            <div class="card-body">
              <h3 class="title">{{ item.title }}</h3>
              <p v-if="item.summary" class="summary">{{ item.summary }}</p>
              <div v-if="item.tags && item.tags.length" class="tag-row">
                <span v-for="t in item.tags.slice(0, 4)" :key="t.id" class="tag">#{{ t.name }}</span>
              </div>
              <div class="meta">
                <span v-if="item.coupon_amount" class="coupon">券 ¥{{ money(item.coupon_amount) }}</span>
                <span v-if="finalPrice(item) !== null" class="num price">
                  <span class="price-note">券后</span>¥{{ money(finalPrice(item)) }}
                </span>
                <span v-else-if="item.price !== null" class="num price">¥{{ money(item.price) }}</span>
                <span v-else-if="item.price_text" class="price-text">{{ item.price_text }}</span>
                <span v-else class="price-text free">免费</span>
                <span v-if="item.original_price" class="original">¥{{ money(item.original_price) }}</span>
                <span v-if="item.end_at" class="deadline">{{ deadline(item.end_at) }}</span>
                <span class="time">{{ timeAgo(item.published_at) }}</span>
              </div>
            </div>
          </a>
        </li>
      </ul>

      <div ref="footerEl" class="footer-actions">
        <p class="stat num">已显示 {{ state.items.length }} / {{ state.total }} 条</p>
        <p v-if="moreError" class="more-error" role="alert">{{ moreError }}</p>
        <button
          v-if="state.items.length < state.total"
          class="more-btn"
          type="button"
          :disabled="state.loading"
          @click="loadMore"
        >
          {{ state.loading ? '加载中…' : moreError ? '重试' : '加载更多' }}
        </button>
      </div>
    </StateBlock>
  </div>
</template>

<style scoped>
.page {
  padding-top: var(--space-6);
  --section: var(--deal);
}

.page-head {
  display: flex;
  align-items: flex-end;
  gap: var(--space-6);
  justify-content: space-between;
}

.page-head .lede {
  max-width: 46ch;
}

.search {
  display: flex;
  flex: none;
}

.search input {
  width: 240px;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--line);
  border-right: 0;
  border-radius: var(--radius) 0 0 var(--radius);
  background: var(--paper-2);
  font-size: var(--text-sm);
  color: var(--ink);
}

.search button {
  padding: 0 var(--space-4);
  border: 1px solid var(--section);
  background: var(--section);
  color: var(--paper-2);
  border-radius: 0 var(--radius) var(--radius) 0;
  cursor: pointer;
  font-size: var(--text-sm);
}

.search button:hover {
  background: color-mix(in srgb, var(--section) 88%, #000);
}

.filter-bar {
  position: sticky;
  top: var(--masthead-h, 0px);
  z-index: 30;
  background: var(--paper);
  border-bottom: 1px solid var(--line);
  margin-bottom: var(--space-5);
  padding: var(--space-2) 0;
}

.filter-head {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.filter-title {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.1em;
}

.filter-count {
  padding: 0 var(--space-2);
  border: 1px solid color-mix(in srgb, var(--deal) 45%, transparent);
  border-radius: 999px;
  background: color-mix(in srgb, var(--deal) 8%, transparent);
  color: var(--deal);
  font-size: var(--text-xs);
  line-height: 1.7;
}

.filter-summary {
  flex: 1 1 0;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: var(--text-xs);
  color: var(--ink-3);
}

.filter-toggle {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: var(--space-1) var(--space-3);
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--ink-2);
  font-size: var(--text-sm);
  cursor: pointer;
  transition: border-color 0.15s, color 0.15s;
}

.filter-toggle:hover {
  border-color: var(--ink-3);
  color: var(--ink);
}

.filter-arrow {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-right: 1.5px solid currentColor;
  border-bottom: 1.5px solid currentColor;
  transform: translateY(-2px) rotate(45deg);
  transition: transform 0.18s;
}

.filter-toggle[aria-expanded='true'] .filter-arrow {
  transform: translateY(1px) rotate(-135deg);
}

.filter-body {
  padding-top: var(--space-3);
}

.tabs {
  display: flex;
  gap: var(--space-1);
  margin-bottom: var(--space-4);
  border-bottom: 1px solid var(--line);
}

.tab {
  padding: var(--space-2) var(--space-4);
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--ink-3);
  font-size: var(--text-md);
  cursor: pointer;
  transition: color 0.15s, border-color 0.15s;
}

.tab:hover {
  color: var(--ink);
}

.tab.on {
  color: var(--deal);
  border-bottom-color: var(--deal);
  font-weight: 600;
}

.filters {
  display: grid;
  gap: var(--space-2);
}

.filter-row {
  display: flex;
  align-items: baseline;
  gap: var(--space-3);
}

.filter-label {
  flex: none;
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.1em;
  width: 32px;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.chip {
  padding: var(--space-1) var(--space-3);
  border: 1px solid var(--line);
  background: transparent;
  border-radius: var(--radius-sm);
  font-size: var(--text-sm);
  color: var(--ink-2);
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s, color 0.15s;
}

.chip:hover {
  border-color: var(--ink-3);
}

.chip.on {
  background: var(--deal);
  border-color: var(--deal);
  color: var(--paper-2);
}

.chip-count {
  font-size: var(--text-xs);
  opacity: 0.6;
  margin-left: var(--space-1);
}

.grid {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: var(--space-6) var(--space-5);
}

.deal-card {
  border-top: 1px solid var(--line);
  padding-top: var(--space-3);
  min-width: 0;
}

.card-link {
  display: block;
}

.thumb {
  position: relative;
  aspect-ratio: 4 / 3;
  background: var(--paper-2);
  border: 1px solid var(--line-soft);
  overflow: hidden;
  display: grid;
  place-items: center;
}

.thumb.is-empty {
  background: var(--deal-tint);
}

.thumb.is-empty.freebie {
  background: var(--freebie-tint);
}

.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.4s ease;
}

.card-link:hover .thumb img {
  transform: scale(1.035);
}

.fallback {
  font-family: var(--font-display);
  font-size: 44px;
  font-weight: 700;
  color: color-mix(in srgb, var(--deal) 32%, var(--paper-2));
}

.thumb.is-empty.freebie .fallback {
  color: color-mix(in srgb, var(--freebie) 38%, var(--paper-2));
}

.badge {
  position: absolute;
  top: 0;
  left: 0;
  padding: 2px var(--space-2);
  font-size: var(--text-xs);
  letter-spacing: 0.04em;
  color: var(--paper-2);
  background: var(--deal);
}

.badge.freebie {
  background: var(--freebie);
}

.mall {
  position: absolute;
  left: 0;
  bottom: 0;
  padding: 2px var(--space-2);
  background: rgba(17, 51, 43, 0.82);
  color: var(--on-ink-strong);
  font-size: var(--text-xs);
  letter-spacing: 0.04em;
}

.card-body {
  padding-top: var(--space-3);
}

.title {
  margin: 0;
  font-size: var(--text-md);
  font-weight: 500;
  line-height: 1.55;
  color: var(--ink);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-link:hover .title {
  color: var(--deal);
}

.summary {
  margin: var(--space-2) 0 0;
  font-size: var(--text-xs);
  line-height: 1.6;
  color: var(--ink-4);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
  margin-top: var(--space-2);
}

.tag {
  font-size: var(--text-xs);
  color: var(--deal);
  background: color-mix(in srgb, var(--deal) 10%, transparent);
  padding: 1px var(--space-2);
  border-radius: var(--radius-sm);
}

.meta {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-top: var(--space-2);
}

.price {
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--deal);
}

.price-note {
  margin-right: 2px;
  font-size: var(--text-xs);
  font-weight: 400;
  color: var(--ink-4);
}

.price-text {
  font-size: var(--text-sm);
  color: var(--deal);
}

.price-text.free {
  font-weight: 600;
}

.original {
  font-size: var(--text-xs);
  color: var(--ink-4);
  text-decoration: line-through;
}

.coupon {
  font-size: var(--text-xs);
  color: var(--deal);
  background: color-mix(in srgb, var(--deal) 7%, transparent);
  border: 1px dashed color-mix(in srgb, var(--deal) 55%, transparent);
  padding: 0 var(--space-1);
  border-radius: var(--radius-sm);
  font-variant-numeric: tabular-nums;
}

.deadline {
  font-size: var(--text-xs);
  color: var(--up, #b3261e);
}

.time {
  margin-left: auto;
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.footer-actions {
  display: flex;
  align-items: center;
  gap: var(--space-5);
  padding-top: var(--space-5);
  border-top: 1px solid var(--line);
  margin-top: var(--space-6);
}

.stat {
  margin: 0;
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.more-error {
  margin: 0;
  font-size: var(--text-xs);
  color: var(--up);
}

.more-btn {
  margin-left: auto;
  padding: var(--space-2) var(--space-6);
  border: 1px solid var(--section);
  background: transparent;
  color: var(--section);
  border-radius: var(--radius);
  cursor: pointer;
  font-size: var(--text-sm);
}

.more-btn:hover:not(:disabled) {
  background: var(--section);
  color: var(--paper-2);
}

.more-btn:disabled {
  opacity: 0.5;
  cursor: default;
}

@media (max-width: 560px) {
  .page-head {
    flex-direction: column;
    align-items: stretch;
    gap: var(--space-4);
  }
  .search input {
    width: 100%;
    flex: 1;
  }
  .grid {
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: var(--space-5) var(--space-4);
  }
  .filter-bar {
    max-height: 45vh;
    overflow-y: auto;
  }
  .filter-row {
    flex-direction: column;
    gap: var(--space-2);
  }
  .filter-label {
    width: auto;
  }
  .summary {
    display: none;
  }
  .price {
    font-size: var(--text-base);
  }
}
</style>
