<script setup>
import { onMounted, reactive, ref } from 'vue'
import { adminApi } from '../../api/admin'

const state = reactive({ loading: true, error: '', health: null })
const busy = ref('')
const notice = ref('')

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
  busy.value = task
  notice.value = ''
  try {
    const res = await adminApi.collect(task)
    notice.value = res.ok
      ? `「${task}」采集完成，${res.count} 条`
      : `「${task}」失败：${res.error}`
    await load()
  } catch (e) {
    notice.value = e.message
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
      <button type="button" class="refresh" :disabled="state.loading" @click="load">
        {{ state.loading ? '刷新中…' : '刷新' }}
      </button>
    </header>

    <p v-if="state.error" class="err" role="alert">{{ state.error }}</p>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>

    <template v-if="state.health">
      <div class="info-grid">
        <div class="info">
          <span class="info-label">服务状态</span>
          <span class="info-value ok">运行中</span>
        </div>
        <div class="info">
          <span class="info-label">数据库</span>
          <span class="info-value">{{ state.health.db }}</span>
        </div>
        <div class="info">
          <span class="info-label">时区配置</span>
          <span class="info-value mono">{{ state.health.timezone }}</span>
        </div>
        <div class="info">
          <span class="info-label">服务器时间</span>
          <span class="info-value mono">{{ state.health.server_time }}</span>
        </div>
      </div>

      <section class="panel">
        <div class="panel-head">
          <h2>数据量</h2>
          <span class="panel-sub">当前库内记录数</span>
        </div>
        <div class="counts">
          <div v-for="(v, k) in state.health.counts" :key="k" class="count">
            <span class="num count-value">{{ v.toLocaleString('zh-CN') }}</span>
            <span class="count-label">{{ COUNT_LABELS[k] || k }}</span>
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
            <button
              type="button"
              class="task-btn"
              :disabled="Boolean(busy)"
              @click="collect(t.key)"
            >
              {{ busy === t.key ? '执行中…' : '立即采集' }}
            </button>
          </div>
        </div>
      </section>

      <section class="panel note-panel">
        <div class="panel-head">
          <h2>部署提示</h2>
        </div>
        <ul class="tips">
          <li>
            部署在国外服务器时，所有入库与统计时间仍按
            <code>{{ state.health.timezone }}</code> 计算，在 <code>backend/.env</code> 的
            <code>TZ_NAME</code> 调整。
          </li>
          <li>反向代理需透传真实 IP（<code>X-Forwarded-For</code>），否则油价定位与地区统计会全部落到默认省份。</li>
          <li>管理端令牌在 <code>ADMIN_TOKEN</code> 配置，上线前务必修改默认值。</li>
        </ul>
      </section>
    </template>
  </div>
</template>

<style scoped>
.sys {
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

.refresh {
  padding: 7px 18px;
  border: 1px solid var(--ink);
  background: transparent;
  color: var(--ink);
  border-radius: var(--radius);
  font-size: 12.5px;
  cursor: pointer;
}

.refresh:hover:not(:disabled) {
  background: var(--ink);
  color: var(--paper-2);
}

.err {
  margin: 0 0 16px;
  padding: 10px 14px;
  background: var(--tint-error);
  border-left: 2px solid var(--up);
  font-size: 12.5px;
  color: var(--up);
}

.notice {
  margin: 0 0 16px;
  padding: 10px 14px;
  background: var(--tint-info);
  border-left: 2px solid var(--oil);
  font-size: 12.5px;
  color: var(--ink-2);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1px;
  background: var(--line);
  border: 1px solid var(--line);
  margin-bottom: 20px;
}

.info {
  background: var(--paper-2);
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.info-label {
  font-size: 11px;
  color: var(--ink-4);
  letter-spacing: 0.04em;
}

.info-value {
  font-size: 16px;
  font-weight: 600;
}

.info-value.ok {
  color: var(--down);
}

.info-value.mono {
  font-family: var(--font-num);
  font-size: 14px;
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

.counts {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 1px;
  background: var(--line-soft);
  border: 1px solid var(--line-soft);
}

.count {
  background: var(--paper-2);
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.count-value {
  font-size: 21px;
  font-weight: 600;
}

.count-label {
  font-size: 11px;
  color: var(--ink-4);
}

.tasks {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 10px;
}

.task {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 14px;
  border: 1px solid var(--line-soft);
}

.task-info {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.task-label {
  font-size: 13px;
}

.task-desc {
  font-size: 11px;
  color: var(--ink-4);
}

.task-btn {
  flex: none;
  padding: 5px 12px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--ink-2);
  border-radius: 2px;
  font-size: 11.5px;
  cursor: pointer;
}

.task-btn:hover:not(:disabled) {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--paper-2);
}

.task-btn:disabled {
  opacity: 0.5;
  cursor: default;
}

.tips {
  margin: 0;
  padding-left: 18px;
  font-size: 12.5px;
  line-height: 1.85;
  color: var(--ink-2);
}

.tips code {
  font-family: var(--font-num);
  background: var(--paper);
  padding: 1px 5px;
  border-radius: 2px;
  font-size: 11.5px;
}

@media (max-width: 860px) {
  .info-grid {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 520px) {
  .info-grid {
    grid-template-columns: 1fr;
  }
}
</style>
