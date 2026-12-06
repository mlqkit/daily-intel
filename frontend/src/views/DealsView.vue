<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { money, timeAgo } from '../utils/format'
import StateBlock from '../components/StateBlock.vue'

const state = reactive({ loading: true, error: '', items: [], total: 0 })
const facets = reactive({ categories: [], malls: [] })
const page = ref(1)
const size = 24
const activeCat = ref('')
const activeMall = ref('')
const keyword = ref('')

async function load(reset = false) {
  if (reset) page.value = 1
  state.loading = true
  state.error = ''
  try {
    const res = await api.deals({
      page: page.value,
      size,
      keyword: keyword.value.trim() || undefined,
      category: activeCat.value || undefined,
      mall: activeMall.value || undefined,
    })
    state.items = reset ? res.items : [...state.items, ...res.items]
    state.total = res.total
  } catch (e) {
    state.error = e.message
  } finally {
    state.loading = false
  }
}

async function loadFacets() {
  try {
    const res = await api.dealFacets()
    facets.categories = res.categories
    facets.malls = res.malls
  } catch {
    /* 分面失败不阻塞列表 */
  }
}

function pickCat(name) {
  activeCat.value = activeCat.value === name ? '' : name
  load(true)
}

function pickMall(name) {
  activeMall.value = activeMall.value === name ? '' : name
  load(true)
}

function search() {
  load(true)
}

function loadMore() {
  page.value += 1
  load(false)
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
        <p class="kicker">实时好价</p>
        <h1>羊毛福利</h1>
        <p class="lede">全网折扣与优惠券线索，价格随时间变动，下单前请以商家页面为准。</p>
      </div>

      <form class="search" role="search" @submit.prevent="search">
        <input v-model="keyword" type="search" placeholder="搜商品，如 耳机" aria-label="搜索优惠" />
        <button type="submit">搜索</button>
      </form>
    </header>

    <div class="filters" role="group" aria-label="筛选">
      <div class="filter-row">
        <span class="filter-label">分类</span>
        <div class="chips">
          <button
            v-for="c in facets.categories.slice(0, 10)"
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
      <div v-if="facets.malls.length" class="filter-row">
        <span class="filter-label">商城</span>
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
    </div>

    <StateBlock
      :loading="state.loading && !state.items.length"
      :error="state.error"
      :empty="!state.items.length"
      empty-text="这个条件下没有优惠"
      :rows="6"
      @retry="load(true)"
    >
      <ul class="grid">
        <li v-for="item in state.items" :key="item.id" class="card">
          <a :href="item.url" target="_blank" rel="noopener noreferrer" class="card-link">
            <div class="thumb">
              <img
                v-if="item.image"
                :src="item.image"
                :alt="item.title"
                loading="lazy"
                referrerpolicy="no-referrer"
              />
              <span v-else class="fallback">惠</span>
              <span v-if="item.mall" class="mall">{{ item.mall }}</span>
            </div>

            <div class="card-body">
              <h3 class="title">{{ item.title }}</h3>
              <p v-if="item.summary" class="summary">{{ item.summary }}</p>
              <div class="meta">
                <span v-if="item.price !== null" class="num price">¥{{ money(item.price) }}</span>
                <span v-else class="price-text">{{ item.price_text }}</span>
                <span class="time">{{ timeAgo(item.published_at) }}</span>
              </div>
            </div>
          </a>
        </li>
      </ul>

      <div class="footer-actions">
        <p class="stat num">已显示 {{ state.items.length }} / {{ state.total }} 条</p>
        <button
          v-if="state.items.length < state.total"
          class="more-btn"
          type="button"
          :disabled="state.loading"
          @click="loadMore"
        >
          {{ state.loading ? '加载中…' : '加载更多' }}
        </button>
      </div>
    </StateBlock>
  </div>
</template>

<style scoped>
.page {
  padding-top: 34px;
}

.page-head {
  display: flex;
  align-items: flex-end;
  gap: 32px;
  justify-content: space-between;
  border-bottom: 3px solid var(--deal);
  padding-bottom: 18px;
  margin-bottom: 20px;
}

.kicker {
  margin: 0 0 6px;
  font-family: var(--font-display);
  font-size: 12px;
  letter-spacing: 0.32em;
  color: var(--deal);
}

h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(30px, 5vw, 42px);
  letter-spacing: 0.04em;
  line-height: 1.15;
}

.lede {
  margin: 8px 0 0;
  font-size: 13.5px;
  color: var(--ink-3);
  max-width: 46ch;
}

.search {
  display: flex;
  flex: none;
}

.search input {
  width: 220px;
  padding: 9px 12px;
  border: 1px solid var(--line);
  border-right: 0;
  border-radius: var(--radius) 0 0 var(--radius);
  background: var(--paper-2);
  font-size: 13px;
  color: var(--ink);
}

.search button {
  padding: 0 18px;
  border: 1px solid var(--ink);
  background: var(--ink);
  color: var(--paper-2);
  border-radius: 0 var(--radius) var(--radius) 0;
  cursor: pointer;
  font-size: 13px;
}

.filters {
  display: grid;
  gap: 10px;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--line);
  margin-bottom: 24px;
}

.filter-row {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.filter-label {
  flex: none;
  font-size: 12px;
  color: var(--ink-4);
  letter-spacing: 0.1em;
  width: 32px;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.chip {
  padding: 4px 11px;
  border: 1px solid var(--line);
  background: transparent;
  border-radius: 2px;
  font-size: 12.5px;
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
  color: var(--on-ink-strong);
}

.chip-count {
  font-size: 10.5px;
  opacity: 0.6;
  margin-left: 3px;
}

.grid {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 26px 24px;
}

.card {
  border-top: 1px solid var(--line);
  padding-top: 14px;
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
  font-size: 34px;
  color: var(--line);
}

.mall {
  position: absolute;
  left: 0;
  bottom: 0;
  padding: 2px 8px;
  background: rgba(21, 25, 30, 0.82);
  color: var(--on-ink-strong);
  font-size: 10.5px;
  letter-spacing: 0.04em;
}

.card-body {
  padding-top: 11px;
}

.title {
  margin: 0;
  font-size: 14.5px;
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
  margin: 6px 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--ink-4);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.meta {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-top: 9px;
}

.price {
  font-size: 18px;
  font-weight: 600;
  color: var(--deal);
}

.price-text {
  font-size: 12.5px;
  color: var(--deal);
}

.time {
  margin-left: auto;
  font-size: 11px;
  color: var(--ink-4);
}

.footer-actions {
  display: flex;
  align-items: center;
  gap: 20px;
  padding-top: 24px;
  border-top: 1px solid var(--line);
  margin-top: 32px;
}

.stat {
  margin: 0;
  font-size: 12px;
  color: var(--ink-4);
}

.more-btn {
  margin-left: auto;
  padding: 10px 26px;
  border: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  border-radius: var(--radius);
  cursor: pointer;
  font-size: 13.5px;
}

.more-btn:hover:not(:disabled) {
  background: var(--ink);
  color: var(--paper-2);
}

.more-btn:disabled {
  opacity: 0.5;
  cursor: default;
}

@media (max-width: 760px) {
  .page-head {
    flex-direction: column;
    align-items: stretch;
    gap: 16px;
  }
  .search input {
    width: 100%;
    flex: 1;
  }
  .grid {
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 20px 16px;
  }
  .filter-row {
    flex-direction: column;
    gap: 6px;
  }
  .filter-label {
    width: auto;
  }
  .summary {
    display: none;
  }
  .price {
    font-size: 16px;
  }
}
</style>
