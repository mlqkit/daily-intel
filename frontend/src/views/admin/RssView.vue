<script setup>
import { onMounted, reactive, ref } from 'vue'
import { adminApi } from '../../api/admin'

const sources = ref([])
const loading = ref(true)
const error = ref('')
const busy = reactive({})
const notice = ref('')

const form = reactive({ name: '', url: '', category: '综合', max_items: 20 })
const adding = ref(false)
const formError = ref('')

const articles = reactive({ loading: true, items: [], total: 0, page: 1, size: 10 })
const filterSource = ref(null)

async function loadSources() {
  loading.value = true
  error.value = ''
  try {
    sources.value = await adminApi.rssSources()
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function loadArticles(reset = true) {
  if (reset) articles.page = 1
  articles.loading = true
  try {
    const res = await adminApi.rssArticles({
      page: articles.page,
      size: articles.size,
      source_id: filterSource.value || undefined,
    })
    articles.items = reset ? res.items : [...articles.items, ...res.items]
    articles.total = res.total
  } catch (e) {
    error.value = e.message
  } finally {
    articles.loading = false
  }
}

async function addSource() {
  formError.value = ''
  if (!form.name.trim() || !form.url.trim()) {
    formError.value = '名称和 RSS 地址都要填'
    return
  }
  adding.value = true
  try {
    const created = await adminApi.createRss({
      name: form.name.trim(),
      url: form.url.trim(),
      category: form.category.trim() || '综合',
      max_items: Number(form.max_items) || 20,
      enabled: true,
    })
    sources.value.push(created)
    form.name = ''
    form.url = ''
    form.category = '综合'
    form.max_items = 20
    notice.value = `已添加「${created.name}」，点「抓取」立即拉取`
  } catch (e) {
    formError.value = e.message
  } finally {
    adding.value = false
  }
}

async function toggle(source) {
  busy[source.id] = true
  try {
    const updated = await adminApi.updateRss(source.id, { enabled: !source.enabled })
    Object.assign(source, updated)
  } catch (e) {
    notice.value = e.message
  } finally {
    busy[source.id] = false
  }
}

async function fetchOne(source) {
  busy[source.id] = true
  notice.value = ''
  try {
    const res = await adminApi.fetchRss(source.id)
    notice.value = `「${source.name}」新增 ${res.added} 条`
    await loadSources()
    if (filterSource.value === source.id) await loadArticles(true)
  } catch (e) {
    notice.value = e.message
    await loadSources()
  } finally {
    busy[source.id] = false
  }
}

async function fetchAll() {
  busy.all = true
  notice.value = '正在抓取全部源…'
  try {
    const res = await adminApi.fetchAllRss()
    notice.value = res.ok ? `全部源抓取完成，新增 ${res.count} 条` : `抓取失败：${res.error}`
    await loadSources()
    await loadArticles(true)
  } catch (e) {
    notice.value = e.message
  } finally {
    busy.all = false
  }
}

async function removeSource(source) {
  if (!window.confirm(`删除 RSS 源「${source.name}」？已抓取的文章会保留。`)) return
  busy[source.id] = true
  try {
    await adminApi.deleteRss(source.id)
    sources.value = sources.value.filter((s) => s.id !== source.id)
    if (filterSource.value === source.id) {
      filterSource.value = null
      await loadArticles(true)
    }
    notice.value = '已删除'
  } catch (e) {
    notice.value = e.message
  } finally {
    busy[source.id] = false
  }
}

function viewSource(id) {
  filterSource.value = filterSource.value === id ? null : id
  loadArticles(true)
}

async function removeArticle(article) {
  if (!window.confirm('删除这条文章？')) return
  try {
    await adminApi.deleteRssArticle(article.id)
    articles.items = articles.items.filter((a) => a.id !== article.id)
    articles.total = Math.max(0, articles.total - 1)
  } catch (e) {
    notice.value = e.message
  }
}

const fmtTime = (s) => (s ? s.replace('T', ' ').slice(0, 16) : '—')

onMounted(async () => {
  await loadSources()
  await loadArticles(true)
})
</script>

<template>
  <div class="rss">
    <header class="head">
      <div>
        <h1>RSS 配置</h1>
        <p class="sub">添加信息源后，后端每 20 分钟自动抓取一次；也可手动触发。</p>
      </div>
      <button type="button" class="primary" :disabled="busy.all" @click="fetchAll">
        {{ busy.all ? '抓取中…' : '抓取全部源' }}
      </button>
    </header>

    <p v-if="notice" class="notice" role="status">{{ notice }}</p>

    <!-- 新增 -->
    <section class="panel">
      <div class="panel-head">
        <h2>添加订阅源</h2>
        <span class="panel-sub">支持 RSS 2.0 与 Atom</span>
      </div>
      <form class="add-form" @submit.prevent="addSource">
        <label class="field">
          <span>名称</span>
          <input v-model="form.name" type="text" placeholder="如 少数派" maxlength="64" />
        </label>
        <label class="field grow">
          <span>RSS 地址</span>
          <input
            v-model="form.url"
            type="url"
            placeholder="https://example.com/feed"
            maxlength="512"
          />
        </label>
        <label class="field narrow">
          <span>分类</span>
          <input v-model="form.category" type="text" placeholder="综合" maxlength="32" />
        </label>
        <label class="field narrow">
          <span>每次条数</span>
          <input v-model.number="form.max_items" type="number" min="1" max="100" />
        </label>
        <button type="submit" class="add-btn" :disabled="adding">
          {{ adding ? '添加中…' : '添加' }}
        </button>
      </form>
      <p v-if="formError" class="form-err" role="alert">{{ formError }}</p>
    </section>

    <!-- 源列表 -->
    <section class="panel">
      <div class="panel-head">
        <h2>订阅源</h2>
        <span class="panel-sub">{{ sources.length }} 个</span>
      </div>

      <p v-if="error" class="form-err" role="alert">{{ error }}</p>
      <p v-else-if="loading" class="loading">加载中…</p>

      <div v-else class="table-wrap">
        <table class="src-table">
          <thead>
            <tr>
              <th scope="col">名称</th>
              <th scope="col">地址</th>
              <th scope="col">分类</th>
              <th scope="col">状态</th>
              <th scope="col">上次抓取</th>
              <th scope="col">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in sources" :key="s.id" :class="{ off: !s.enabled }">
              <td class="name">{{ s.name }}</td>
              <td class="url" :title="s.url">{{ s.url }}</td>
              <td>{{ s.category }}</td>
              <td>
                <span class="status" :class="s.last_status.startsWith('失败') ? 'bad' : s.last_status ? 'ok' : ''">
                  {{ s.last_status || '未抓取' }}
                </span>
                <span v-if="s.last_count" class="cnt num">+{{ s.last_count }}</span>
              </td>
              <td class="num time">{{ fmtTime(s.last_fetched_at) }}</td>
              <td class="ops">
                <button type="button" :disabled="busy[s.id]" @click="fetchOne(s)">
                  {{ busy[s.id] ? '…' : '抓取' }}
                </button>
                <button type="button" @click="toggle(s)">{{ s.enabled ? '停用' : '启用' }}</button>
                <button type="button" @click="viewSource(s.id)">
                  {{ filterSource === s.id ? '取消筛选' : '文章' }}
                </button>
                <button type="button" class="danger" @click="removeSource(s)">删除</button>
              </td>
            </tr>
            <tr v-if="!sources.length">
              <td colspan="6" class="empty">还没有订阅源，用上方表单添加一个</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- 文章 -->
    <section class="panel">
      <div class="panel-head">
        <h2>已抓取文章</h2>
        <span class="panel-sub">
          {{ articles.total }} 条
          <template v-if="filterSource">· 已筛选来源</template>
        </span>
        <button v-if="filterSource" type="button" class="clear" @click="viewSource(filterSource)">
          清除筛选
        </button>
      </div>

      <p v-if="articles.loading && !articles.items.length" class="loading">加载中…</p>

      <ul v-else class="art-list">
        <li v-for="a in articles.items" :key="a.id" class="art">
          <div class="art-main">
            <a :href="a.link" target="_blank" rel="noopener noreferrer" class="art-title">
              {{ a.title }}
            </a>
            <p v-if="a.summary" class="art-summary">{{ a.summary }}</p>
            <p class="art-meta">
              <span class="src">{{ a.source_name }}</span>
              <span>{{ a.category }}</span>
              <span class="num">{{ fmtTime(a.published_at) }}</span>
            </p>
          </div>
          <button type="button" class="art-del" title="删除" @click="removeArticle(a)">删除</button>
        </li>
        <li v-if="!articles.items.length" class="empty">暂无文章</li>
      </ul>

      <div v-if="articles.items.length < articles.total" class="more-wrap">
        <button type="button" class="more" :disabled="articles.loading" @click="articles.page++; loadArticles(false)">
          {{ articles.loading ? '加载中…' : '加载更多' }}
        </button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.rss {
  max-width: 1180px;
}

.head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  border-bottom: 2px solid var(--ink);
  padding-bottom: 14px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 26px;
  letter-spacing: 0.05em;
}

.sub {
  margin: 5px 0 0;
  font-size: 12px;
  color: var(--ink-4);
}

.primary {
  padding: 9px 20px;
  border: 1px solid var(--ink);
  background: var(--ink);
  color: var(--paper-2);
  border-radius: var(--radius);
  font-size: 13px;
  cursor: pointer;
}

.primary:disabled {
  opacity: 0.6;
  cursor: default;
}

.notice {
  margin: 0 0 16px;
  padding: 10px 14px;
  background: var(--tint-info);
  border-left: 2px solid var(--oil);
  font-size: 12.5px;
  color: var(--ink-2);
}

.panel {
  background: var(--paper-2);
  border: 1px solid var(--line);
  padding: 16px 18px;
  margin-bottom: 20px;
}

.panel-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 14px;
}

.panel-head h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 15px;
  letter-spacing: 0.06em;
}

.panel-sub {
  font-size: 11px;
  color: var(--ink-4);
}

.clear {
  margin-left: auto;
  border: 0;
  background: transparent;
  color: var(--ink-3);
  font-size: 11.5px;
  cursor: pointer;
  border-bottom: 1px solid var(--line);
  padding: 0;
}

.add-form {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: flex-end;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 120px;
}

.field.grow {
  flex: 1;
  min-width: 240px;
}

.field.narrow {
  width: 96px;
}

.field span {
  font-size: 11px;
  color: var(--ink-4);
}

.field input {
  padding: 8px 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--paper-2);
  font-size: 13px;
  color: var(--ink);
  width: 100%;
}

.add-btn {
  padding: 8px 20px;
  border: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  border-radius: var(--radius);
  font-size: 13px;
  cursor: pointer;
  height: 34px;
}

.add-btn:hover:not(:disabled) {
  background: var(--ink);
  color: var(--paper-2);
}

.add-btn:disabled {
  opacity: 0.5;
  cursor: default;
}

.form-err {
  margin: 10px 0 0;
  font-size: 12px;
  color: var(--up);
}

.loading {
  margin: 0;
  padding: 20px 0;
  font-size: 12.5px;
  color: var(--ink-4);
}

.table-wrap {
  overflow-x: auto;
}

.src-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
  min-width: 720px;
}

.src-table th {
  text-align: left;
  font-weight: 500;
  font-size: 11px;
  color: var(--ink-4);
  padding: 8px 10px;
  border-bottom: 1px solid var(--line);
  white-space: nowrap;
}

.src-table td {
  padding: 9px 10px;
  border-bottom: 1px solid var(--line-soft);
  vertical-align: middle;
}

.src-table tr.off td {
  opacity: 0.55;
}

.name {
  font-weight: 600;
  white-space: nowrap;
}

.url {
  max-width: 240px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--ink-3);
  font-family: var(--font-num);
  font-size: 11.5px;
}

.status {
  font-size: 11.5px;
  color: var(--ink-4);
}

.status.ok {
  color: var(--down);
}

.status.bad {
  color: var(--up);
}

.cnt {
  margin-left: 6px;
  font-size: 10.5px;
  color: var(--ink-4);
}

.time {
  font-size: 11.5px;
  color: var(--ink-3);
  white-space: nowrap;
}

.ops {
  white-space: nowrap;
}

.ops button {
  margin-right: 4px;
  padding: 4px 9px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--ink-2);
  border-radius: 2px;
  font-size: 11.5px;
  cursor: pointer;
}

.ops button:hover:not(:disabled) {
  border-color: var(--ink);
}

.ops button.danger:hover {
  border-color: var(--up);
  color: var(--up);
}

.ops button:disabled {
  opacity: 0.5;
  cursor: default;
}

.empty {
  text-align: center !important;
  color: var(--ink-4) !important;
  padding: 24px 10px !important;
}

.art-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.art {
  display: flex;
  gap: 16px;
  padding: 13px 0;
  border-bottom: 1px dotted var(--line);
}

.art:last-child {
  border-bottom: 0;
}

.art-main {
  min-width: 0;
  flex: 1;
}

.art-title {
  display: block;
  font-size: 13.5px;
  color: var(--ink);
  line-height: 1.55;
}

.art-title:hover {
  text-decoration: underline;
  text-decoration-color: var(--line);
  text-underline-offset: 3px;
}

.art-summary {
  margin: 5px 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--ink-4);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.art-meta {
  display: flex;
  gap: 12px;
  margin: 6px 0 0;
  font-size: 11px;
  color: var(--ink-4);
}

.art-meta .src {
  color: var(--flash);
}

.art-del {
  flex: none;
  align-self: flex-start;
  padding: 4px 9px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--ink-3);
  border-radius: 2px;
  font-size: 11.5px;
  cursor: pointer;
}

.art-del:hover {
  border-color: var(--up);
  color: var(--up);
}

.more-wrap {
  display: flex;
  justify-content: center;
  padding-top: 14px;
}

.more {
  padding: 8px 24px;
  border: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  border-radius: var(--radius);
  font-size: 12.5px;
  cursor: pointer;
}

.more:hover:not(:disabled) {
  background: var(--ink);
  color: var(--paper-2);
}

@media (max-width: 700px) {
  .field.grow,
  .field.narrow,
  .field {
    width: 100%;
    min-width: 0;
  }
  .add-btn {
    width: 100%;
  }
}
</style>
