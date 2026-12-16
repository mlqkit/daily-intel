<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { clockTime, dayLabel } from '../utils/format'
import StateBlock from '../components/StateBlock.vue'
import { useInfiniteScroll } from '../composables/useInfiniteScroll'

const state = reactive({ loading: true, error: '', items: [], total: 0 })
const page = ref(1)
const size = 20
const keyword = ref('')
const moreError = ref('')

async function load(reset = false) {
  const target = reset ? 1 : page.value + 1
  state.loading = true
  state.error = ''
  moreError.value = ''
  try {
    const res = await api.flashes({
      page: target,
      size,
      keyword: keyword.value.trim() || undefined,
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
  --section: var(--flash);
}

/* 栏目标题颜色由栏目专色驱动 */
.page-head {
  display: flex;
  align-items: flex-end;
  gap: var(--space-6);
  justify-content: space-between;
}

.page-head .lede {
  max-width: 42ch;
}

/* 搜索框（全局 .search 不存在，按本页需要保留） */
.search {
  display: flex;
  flex: none;
}

.search input {
  width: 230px;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--line);
  border-right: 0;
  border-radius: var(--radius) 0 0 var(--radius);
  background: var(--paper-2);
  font-size: var(--text-sm);
  color: var(--ink);
}

.search input::placeholder {
  color: var(--ink-4);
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

.day {
  margin-bottom: var(--space-6);
}

.day-label {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  margin: 0 0 var(--space-1);
  font-family: var(--font-display);
  font-size: var(--text-md);
  letter-spacing: 0.1em;
  padding-bottom: var(--space-2);
  border-bottom: 1px solid var(--line);
}

.day-label .count {
  font-family: var(--font-num);
  font-size: var(--text-xs);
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
  gap: var(--space-5);
  padding: var(--space-4) 0;
  border-bottom: 1px dotted var(--line);
}

.row:hover {
  background: rgba(255, 255, 255, 0.4);
}

.clock {
  font-size: var(--text-md);
  font-weight: 600;
  color: var(--flash);
  padding-top: 1px;
}

.content {
  min-width: 0;
}

.text {
  display: block;
  font-size: var(--text-md);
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
  gap: var(--space-2);
  margin-top: var(--space-2);
  flex-wrap: wrap;
}

.tag {
  font-size: var(--text-xs);
  color: var(--flash);
  border: 1px solid var(--line);
  padding: 1px var(--space-2);
  border-radius: var(--radius-sm);
}

.footer-actions {
  display: flex;
  align-items: center;
  gap: var(--space-5);
  padding-top: var(--space-5);
  border-top: 1px solid var(--line);
  margin-top: var(--space-2);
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
  .row {
    grid-template-columns: 54px minmax(0, 1fr);
    gap: var(--space-3);
  }
  .clock {
    font-size: var(--text-sm);
  }
}
</style>
