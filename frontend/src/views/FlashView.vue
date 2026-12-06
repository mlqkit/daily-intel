<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { clockTime, dayLabel } from '../utils/format'
import StateBlock from '../components/StateBlock.vue'

const state = reactive({ loading: true, error: '', items: [], total: 0 })
const page = ref(1)
const size = 20
const keyword = ref('')

async function load(reset = false) {
  if (reset) page.value = 1
  state.loading = true
  state.error = ''
  try {
    const res = await api.flashes({
      page: page.value,
      size,
      keyword: keyword.value.trim() || undefined,
    })
    state.items = reset ? res.items : [...state.items, ...res.items]
    state.total = res.total
  } catch (e) {
    state.error = e.message
  } finally {
    state.loading = false
  }
}

function search() {
  load(true)
}

function loadMore() {
  page.value += 1
  load(false)
}

onMounted(() => load(true))

const groups = () => {
  const map = new Map()
  for (const item of state.items) {
    const label = dayLabel(item.published_at)
    if (!map.has(label)) map.set(label, [])
    map.get(label).push(item)
  }
  return [...map.entries()]
}
</script>

<template>
  <div class="shell page">
    <header class="page-head">
      <div class="titles">
        <p class="kicker">7×24 实时</p>
        <h1>情报快讯</h1>
        <p class="lede">财经、政策与市场动态的分钟级记录，按时间倒序排列。</p>
      </div>

      <form class="search" role="search" @submit.prevent="search">
        <input
          v-model="keyword"
          type="search"
          placeholder="搜索关键词，如 美联储"
          aria-label="搜索快讯"
        />
        <button type="submit">搜索</button>
      </form>
    </header>

    <StateBlock
      :loading="state.loading && !state.items.length"
      :error="state.error"
      :empty="!state.items.length"
      empty-text="没有找到相关快讯"
      :rows="8"
      @retry="load(true)"
    >
      <div class="timeline">
        <section v-for="[label, items] in groups()" :key="label" class="day">
          <h2 class="day-label">
            <span>{{ label }}</span>
            <span class="count num">{{ items.length }} 条</span>
          </h2>

          <ol class="list">
            <li v-for="item in items" :key="item.id" class="row">
              <time class="num clock" :datetime="item.published_at">
                {{ clockTime(item.published_at) }}
              </time>
              <div class="content">
                <a
                  v-if="item.url"
                  :href="item.url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="text"
                  >{{ item.content }}</a
                >
                <span v-else class="text">{{ item.content }}</span>
                <div v-if="item.tags" class="tags">
                  <span v-for="t in item.tags.split(',')" :key="t" class="tag">{{ t }}</span>
                </div>
              </div>
            </li>
          </ol>
        </section>
      </div>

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
  border-bottom: 3px solid var(--flash);
  padding-bottom: 18px;
  margin-bottom: 26px;
}

.kicker {
  margin: 0 0 6px;
  font-family: var(--font-display);
  font-size: 12px;
  letter-spacing: 0.32em;
  color: var(--flash);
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
  max-width: 42ch;
}

.search {
  display: flex;
  flex: none;
}

.search input {
  width: 230px;
  padding: 9px 12px;
  border: 1px solid var(--line);
  border-right: 0;
  border-radius: var(--radius) 0 0 var(--radius);
  background: var(--paper-2);
  font-size: 13px;
  color: var(--ink);
}

.search input::placeholder {
  color: var(--ink-4);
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

.search button:hover {
  background: var(--ink-2);
}

.day {
  margin-bottom: 34px;
}

.day-label {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin: 0 0 4px;
  font-family: var(--font-display);
  font-size: 15px;
  letter-spacing: 0.1em;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--line);
}

.day-label .count {
  font-family: var(--font-num);
  font-size: 11.5px;
  color: var(--ink-4);
  letter-spacing: 0;
}

.list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.row {
  display: grid;
  grid-template-columns: 74px minmax(0, 1fr);
  gap: 20px;
  padding: 16px 0;
  border-bottom: 1px dotted var(--line);
}

.row:hover {
  background: rgba(255, 255, 255, 0.4);
}

.clock {
  font-size: 15px;
  font-weight: 600;
  color: var(--flash);
  padding-top: 1px;
}

.content {
  min-width: 0;
}

.text {
  display: block;
  font-size: 15px;
  line-height: 1.75;
  color: var(--ink-2);
  max-width: 78ch;
}

a.text:hover {
  color: var(--ink);
  text-decoration: underline;
  text-decoration-color: var(--line);
  text-underline-offset: 3px;
}

.tags {
  display: flex;
  gap: 6px;
  margin-top: 8px;
  flex-wrap: wrap;
}

.tag {
  font-size: 11px;
  color: var(--flash);
  border: 1px solid #c3cfd9;
  padding: 1px 7px;
  border-radius: 2px;
}

.footer-actions {
  display: flex;
  align-items: center;
  gap: 20px;
  padding-top: 24px;
  border-top: 1px solid var(--line);
  margin-top: 8px;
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
  .row {
    grid-template-columns: 54px minmax(0, 1fr);
    gap: 12px;
  }
  .clock {
    font-size: 13.5px;
  }
}
</style>
