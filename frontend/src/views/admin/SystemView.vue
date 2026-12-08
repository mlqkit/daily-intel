<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import 'element-plus/es/components/message/style/css'
import { Refresh, VideoPlay } from '@element-plus/icons-vue'
import { adminApi } from '../../api/admin'

const state = reactive({ loading: true, error: '', health: null })
const busy = ref('')

const TASKS = [
  { key: 'flash', label: '情报快讯', desc: '新浪财经 7×24' },
  { key: 'deals', label: '羊毛福利', desc: '值得海淘 + 去重' },
  { key: 'quotes', label: '实时行情', desc: '黄金 / 原油' },
  { key: 'kline', label: '历史日线', desc: '伦敦金 / 原油' },
  { key: 'fuel', label: '各地油价', desc: '全国分省' },
  { key: 'rss', label: 'RSS 文章', desc: '全部启用的源' },
]

const COUNT_LABELS = {
  flash: '快讯',
  deals: '羊毛',
  quotes: '行情品种',
  kline: '日线点位',
  fuel: '省份油价',
  rss_sources: 'RSS 源',
  rss_articles: 'RSS 文章',
  page_views: '访问记录',
}

async function load() {
  state.loading = true
  state.error = ''
  try {
    state.health = await adminApi.health()
  } catch (e) {
    state.error = e.message
  } finally {
    state.loading = false
  }
}

async function collect(task) {
  const meta = TASKS.find((t) => t.key === task)
  busy.value = task
  try {
    const res = await adminApi.collect(task)
    if (res.ok) ElMessage.success(`「${meta?.label || task}」采集完成，${res.count} 条`)
    else ElMessage.error(`「${meta?.label || task}」失败：${res.error || '未知原因'}`)
    await load()
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    busy.value = ''
  }
}

onMounted(load)
</script>

<template>
  <div class="sys">
    <header class="head">
      <div>
        <h1>系统状态</h1>
        <p class="sub">数据量、时区与采集任务</p>
      </div>
      <el-button :icon="Refresh" :loading="state.loading" @click="load">
        {{ state.loading ? '刷新中…' : '刷新' }}
      </el-button>
    </header>

    <el-alert
      v-if="state.error"
      :title="state.error"
      type="error"
      show-icon
      :closable="false"
      class="page-alert"
    />

    <el-skeleton v-if="state.loading && !state.health" :rows="6" animated />

    <template v-else-if="state.health">
      <el-descriptions :column="4" border class="info-desc">
        <el-descriptions-item label="服务状态">
          <el-tag type="success" effect="plain" size="small" disable-transitions>运行中</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="数据库">{{ state.health.db }}</el-descriptions-item>
        <el-descriptions-item label="时区配置">
          <span class="num">{{ state.health.timezone }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="服务器时间">
          <span class="num">{{ state.health.server_time }}</span>
        </el-descriptions-item>
      </el-descriptions>

      <section class="panel">
        <div class="panel-head">
          <h2>数据量</h2>
          <span class="panel-sub">当前库内记录数</span>
        </div>
        <div class="counts">
          <div v-for="(v, k) in state.health.counts" :key="k" class="count">
            <el-statistic :value="Number(v)" group-separator=",">
              <template #title>
                <span class="count-label">{{ COUNT_LABELS[k] || k }}</span>
              </template>
            </el-statistic>
          </div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>手动采集</h2>
          <span class="panel-sub">定时任务会自动执行，这里可立即触发一次</span>
        </div>
        <div class="tasks">
          <div v-for="t in TASKS" :key="t.key" class="task">
            <div class="task-info">
              <span class="task-label">{{ t.label }}</span>
              <span class="task-desc">{{ t.desc }}</span>
            </div>
            <el-button
              :icon="VideoPlay"
              :loading="busy === t.key"
              :disabled="Boolean(busy) && busy !== t.key"
              @click="collect(t.key)"
            >
              {{ busy === t.key ? '执行中…' : '立即采集' }}
            </el-button>
          </div>
        </div>
      </section>

      <el-alert type="info" :closable="false" show-icon class="tips-alert">
        <template #title>部署提示</template>
        <ul class="tips">
          <li>
            部署在国外服务器时，所有入库与统计时间仍按
            <code>{{ state.health.timezone }}</code> 计算，在 <code>backend/.env</code> 的
            <code>TZ_NAME</code> 调整。
          </li>
          <li>
            反向代理需透传真实 IP（<code>X-Forwarded-For</code>），否则油价定位与地区统计会全部落到默认省份。
          </li>
          <li>管理端令牌在 <code>ADMIN_TOKEN</code> 配置，上线前务必修改默认值。</li>
        </ul>
      </el-alert>
    </template>
  </div>
</template>

<style scoped>
.sys {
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

.info-desc {
  margin-bottom: var(--space-5);
}

.info-desc :deep(.el-descriptions__label) {
  width: 88px;
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--ink-4);
  background: var(--admin-subtle);
}

.info-desc :deep(.el-descriptions__content) {
  color: var(--ink);
  font-size: var(--text-sm);
}

.info-desc :deep(.el-descriptions__cell) {
  padding: var(--space-2) var(--space-3);
}

.panel {
  background: var(--admin-surface);
  border: 1px solid var(--line);
  padding: var(--space-4);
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

.counts {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(128px, 1fr));
  gap: 1px;
  background: var(--line-soft);
  border: 1px solid var(--line-soft);
}

.count {
  background: var(--admin-surface);
  padding: var(--space-3);
}

.count :deep(.el-statistic__head) {
  margin-bottom: 2px;
}

.count :deep(.el-statistic__number) {
  font-family: var(--font-num);
  font-size: var(--text-2xl);
  font-weight: 600;
  color: var(--ink);
  letter-spacing: -0.01em;
}

.count-label {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.tasks {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: var(--space-2);
}

.task {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-3);
  border: 1px solid var(--line-soft);
  transition: border-color 0.2s;
}

.task:hover {
  border-color: var(--ink-4);
}

.task-info {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.task-label {
  font-size: var(--text-sm);
}

.task-desc {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.task :deep(.el-button) {
  flex: none;
  font-size: var(--text-sm);
}

.tips-alert {
  align-items: flex-start;
}

.tips {
  margin: var(--space-2) 0 0;
  padding-left: var(--space-4);
  font-size: var(--text-sm);
  line-height: 1.85;
  color: var(--ink-2);
}

.tips code {
  font-family: var(--font-num);
  background: var(--admin-subtle);
  padding: 1px 5px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
}

:deep(.el-skeleton) {
  padding: var(--space-2) 0;
}
</style>
