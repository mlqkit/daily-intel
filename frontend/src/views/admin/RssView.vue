<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import 'element-plus/es/components/message/style/css'
import 'element-plus/es/components/message-box/style/css'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { adminApi } from '../../api/admin'

const sources = ref([])
const loading = ref(true)
const error = ref('')
const busy = reactive({})

const form = reactive({ name: '', url: '', category: '综合', max_items: 20 })
const adding = ref(false)
const formError = ref('')

const articles = reactive({
  loading: true,
  error: '',
  items: [],
  total: 0,
  page: 1,
  size: 10,
})
const filterSource = ref(null)

const filterSourceName = computed(
  () => sources.value.find((s) => s.id === filterSource.value)?.name || '',
)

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
  articles.error = ''
  try {
    const res = await adminApi.rssArticles({
      page: articles.page,
      size: articles.size,
      source_id: filterSource.value || undefined,
    })
    articles.items = reset ? res.items : [...articles.items, ...res.items]
    articles.total = res.total
  } catch (e) {
    articles.error = e.message
  } finally {
    articles.loading = false
  }
}

function loadMore() {
  articles.page += 1
  loadArticles(false)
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
    ElMessage.success(`已添加「${created.name}」，点「抓取」立即拉取`)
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
    ElMessage.success(`已${updated.enabled ? '启用' : '停用'}「${updated.name}」`)
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    busy[source.id] = false
  }
}

async function fetchOne(source) {
  busy[source.id] = true
  try {
    const res = await adminApi.fetchRss(source.id)
    ElMessage.success(`「${source.name}」新增 ${res.added} 条`)
    await loadSources()
    if (filterSource.value === source.id) await loadArticles(true)
  } catch (e) {
    ElMessage.error(e.message)
    await loadSources()
  } finally {
    busy[source.id] = false
  }
}

async function fetchAll() {
  busy.all = true
  try {
    const res = await adminApi.fetchAllRss()
    if (res.ok) ElMessage.success(`全部源抓取完成，新增 ${res.count} 条`)
    else ElMessage.error(`抓取失败：${res.error || '未知原因'}`)
    await loadSources()
    await loadArticles(true)
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    busy.all = false
  }
}

async function removeSource(source) {
  try {
    await ElMessageBox.confirm(
      `删除 RSS 源「${source.name}」？已抓取的文章会保留。`,
      '删除订阅源',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
      },
    )
  } catch {
    return
  }

  busy[source.id] = true
  try {
    await adminApi.deleteRss(source.id)
    sources.value = sources.value.filter((s) => s.id !== source.id)
    if (filterSource.value === source.id) {
      filterSource.value = null
      await loadArticles(true)
    }
    ElMessage.success('已删除')
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    busy[source.id] = false
  }
}

function viewSource(id) {
  filterSource.value = filterSource.value === id ? null : id
  loadArticles(true)
}

function clearFilter() {
  filterSource.value = null
  loadArticles(true)
}

async function removeArticle(article) {
  try {
    await ElMessageBox.confirm('删除这条文章？', '删除文章', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      confirmButtonClass: 'el-button--danger',
    })
  } catch {
    return
  }

  try {
    await adminApi.deleteRssArticle(article.id)
    articles.items = articles.items.filter((a) => a.id !== article.id)
    articles.total = Math.max(0, articles.total - 1)
    ElMessage.success('已删除')
  } catch (e) {
    ElMessage.error(e.message)
  }
}

function statusMeta(source) {
  if (!source.last_status) return { type: 'info', label: '未抓取' }
  if (source.last_status.startsWith('失败')) return { type: 'danger', label: '失败' }
  return { type: 'success', label: '正常' }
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
      <el-button type="primary" :icon="Refresh" :loading="busy.all" @click="fetchAll">
        {{ busy.all ? '抓取中…' : '抓取全部源' }}
      </el-button>
    </header>

    <el-alert
      v-if="error"
      :title="error"
      type="error"
      show-icon
      :closable="false"
      class="page-alert"
    />

    <!-- 新增 -->
    <section class="panel">
      <div class="panel-head">
        <h2>添加订阅源</h2>
        <span class="panel-sub">支持 RSS 2.0 与 Atom</span>
      </div>

      <el-form :model="form" label-position="top" class="add-form" @submit.prevent="addSource">
        <el-form-item label="名称">
          <el-input v-model="form.name" placeholder="如 少数派" maxlength="64" />
        </el-form-item>
        <el-form-item label="RSS 地址" class="grow">
          <el-input v-model="form.url" placeholder="https://example.com/feed" maxlength="512" />
        </el-form-item>
        <el-form-item label="分类">
          <el-input v-model="form.category" placeholder="综合" maxlength="32" />
        </el-form-item>
        <el-form-item label="每次条数">
          <el-input-number v-model="form.max_items" :min="1" :max="100" controls-position="right" />
        </el-form-item>
        <div class="form-action">
          <el-button type="primary" native-type="submit" :icon="Plus" :loading="adding">
            {{ adding ? '添加中…' : '添加' }}
          </el-button>
        </div>
      </el-form>

      <el-alert
        v-if="formError"
        :title="formError"
        type="error"
        show-icon
        :closable="false"
        class="form-err"
      />
    </section>

    <!-- 源列表 -->
    <section class="panel">
      <div class="panel-head">
        <h2>订阅源</h2>
        <span class="panel-sub">{{ sources.length }} 个</span>
      </div>

      <el-skeleton v-if="loading" :rows="4" animated />

      <el-table
        v-else
        :data="sources"
        size="small"
        class="src-table"
        empty-text="还没有订阅源，用上方表单添加一个"
      >
        <el-table-column label="启用" width="62" align="center">
          <template #default="{ row }">
            <el-switch
              :model-value="row.enabled"
              :loading="busy[row.id]"
              :aria-label="`${row.name} 启用`"
              @change="toggle(row)"
            />
          </template>
        </el-table-column>

        <el-table-column label="名称" min-width="128">
          <template #default="{ row }">
            <span class="name">{{ row.name }}</span>
            <el-tag v-if="!row.enabled" size="small" type="info" effect="plain" disable-transitions class="off-tag">
              停用
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="地址" min-width="230" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="url">{{ row.url }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="category" label="分类" width="86" />

        <el-table-column label="状态" width="140">
          <template #default="{ row }">
            <el-tooltip
              v-if="statusMeta(row).type === 'danger'"
              :content="row.last_status"
              placement="top"
            >
              <el-tag size="small" type="danger" effect="plain" disable-transitions>失败</el-tag>
            </el-tooltip>
            <el-tag v-else size="small" :type="statusMeta(row).type" effect="plain" disable-transitions>
              {{ statusMeta(row).label }}
            </el-tag>
            <span v-if="row.last_count" class="cnt num">+{{ row.last_count }}</span>
          </template>
        </el-table-column>

        <el-table-column label="上次抓取" width="146">
          <template #default="{ row }">
            <span class="num time">{{ fmtTime(row.last_fetched_at) }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="186" align="right">
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              :loading="busy[row.id]"
              @click="fetchOne(row)"
            >
              抓取
            </el-button>
            <el-button link size="small" @click="viewSource(row.id)">
              {{ filterSource === row.id ? '取消筛选' : '文章' }}
            </el-button>
            <el-button link type="danger" size="small" @click="removeSource(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <!-- 文章 -->
    <section class="panel">
      <div class="panel-head">
        <h2>已抓取文章</h2>
        <span class="panel-sub">{{ articles.total }} 条</span>
        <el-tag
          v-if="filterSource"
          size="small"
          type="info"
          effect="plain"
          disable-transitions
          closable
          class="filter-tag"
          @close="clearFilter"
        >
          来源：{{ filterSourceName || '已筛选' }}
        </el-tag>
      </div>

      <el-alert
        v-if="articles.error"
        :title="articles.error"
        type="error"
        show-icon
        :closable="false"
      />
      <el-skeleton v-else-if="articles.loading && !articles.items.length" :rows="5" animated />
      <el-empty v-else-if="!articles.items.length" description="暂无文章" :image-size="70" />

      <template v-else>
        <ul class="art-list">
          <li v-for="a in articles.items" :key="a.id" class="art">
            <div class="art-main">
              <a :href="a.link" target="_blank" rel="noopener noreferrer" class="art-title">
                {{ a.title }}
              </a>
              <p v-if="a.summary" class="art-summary">{{ a.summary }}</p>
              <p class="art-meta">
                <el-tag size="small" effect="plain" disable-transitions>{{ a.source_name }}</el-tag>
                <el-tag size="small" type="info" effect="plain" disable-transitions>{{ a.category }}</el-tag>
                <span class="num">{{ fmtTime(a.published_at) }}</span>
              </p>
            </div>
            <el-button link type="danger" size="small" @click="removeArticle(a)">删除</el-button>
          </li>
        </ul>

        <div v-if="articles.items.length < articles.total" class="more-wrap">
          <el-button :loading="articles.loading" @click="loadMore">
            {{ articles.loading ? '加载中…' : '加载更多' }}
          </el-button>
        </div>
      </template>
    </section>
  </div>
</template>

<style scoped>
.rss {
  width: 100%;
}

.head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-5);
  border-bottom: 2px solid var(--ink);
  padding-bottom: var(--space-3);
  margin-bottom: var(--space-5);
  flex-wrap: wrap;
}

h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  letter-spacing: 0.05em;
}

.sub {
  margin: var(--space-1) 0 0;
  font-size: var(--text-sm);
  color: var(--ink-4);
}

.page-alert {
  margin-bottom: var(--space-4);
}

.panel {
  background: var(--admin-surface);
  border: 1px solid var(--line);
  padding: var(--space-4) var(--space-4);
  margin-bottom: var(--space-5);
}

.panel-head {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  margin-bottom: var(--space-3);
}

.panel-head h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-md);
  letter-spacing: 0.06em;
}

.panel-sub {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.filter-tag {
  margin-left: auto;
  align-self: center;
}

/* 新增表单 */
.add-form {
  display: grid;
  grid-template-columns: minmax(0, 130px) minmax(0, 1fr) minmax(0, 110px) minmax(0, 110px) minmax(0, 92px);
  gap: 0 var(--space-3);
  align-items: end;
}

@media (max-width: 1100px) {
  .add-form {
    grid-template-columns: minmax(0, 1fr) minmax(0, 2fr) minmax(0, 1fr);
    row-gap: var(--space-3);
  }

  .add-form .form-action {
    grid-column: 1 / -1;
  }
}

.add-form :deep(.el-form-item) {
  margin-bottom: 0;
}

.add-form :deep(.el-form-item__label) {
  font-size: var(--text-xs);
  line-height: 1.4;
  color: var(--ink-4);
  padding-bottom: 5px;
}

.add-form :deep(.el-input-number) {
  width: 100%;
}

.form-action {
  padding-bottom: 1px;
}

.form-err {
  margin-top: var(--space-3);
}

/* 表格 */
.src-table {
  font-size: var(--text-sm);
}

.name {
  font-weight: 600;
  color: var(--ink);
}

.off-tag {
  margin-left: 6px;
}

.url {
  font-family: var(--font-num);
  font-size: var(--text-xs);
  color: var(--ink-3);
}

.cnt {
  margin-left: 6px;
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.time {
  font-size: var(--text-xs);
  color: var(--ink-3);
  white-space: nowrap;
}

/* 文章 */
.art-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.art {
  display: flex;
  gap: var(--space-4);
  padding: var(--space-3) 0;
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
  font-size: var(--text-base);
  color: var(--ink);
  line-height: 1.55;
}

.art-title:hover {
  text-decoration: underline;
  text-decoration-color: var(--line);
  text-underline-offset: 3px;
}

.art-summary {
  margin: var(--space-1) 0 0;
  font-size: var(--text-sm);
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
  align-items: center;
  gap: var(--space-2);
  margin: var(--space-2) 0 0;
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.more-wrap {
  display: flex;
  justify-content: center;
  padding-top: var(--space-3);
}

:deep(.el-empty) {
  padding: var(--space-3) 0;
}

:deep(.el-skeleton) {
  padding: var(--space-2) 0;
}
</style>
