<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import 'element-plus/es/components/message/style/css'
import { Refresh } from '@element-plus/icons-vue'
import { adminApi } from '../../api/admin'
import TrafficChart from '../../components/TrafficChart.vue'

const days = ref(14)
const loading = ref(false)
const data = ref({ rows: [], by_platform: [], today: [], trend: [], devices: [], top_ips: [] })

const DAY_OPTIONS = [7, 14, 30]

const todayClicks = computed(() => data.value.today.reduce((s, x) => s + x.clicks, 0))
const todayVisitors = computed(() => data.value.today.reduce((s, x) => s + x.visitors, 0))
const rangeClicks = computed(() => data.value.by_platform.reduce((s, x) => s + x.clicks, 0))

const trendLabels = computed(() => data.value.trend.map((t) => t.date.slice(5)))
const trendSeries = computed(() => [
  { name: '点击次数', data: data.value.trend.map((t) => t.clicks) },
  { name: '点击人数', data: data.value.trend.map((t) => t.visitors) },
])

const deviceLabels = computed(() => data.value.devices.map((d) => deviceLabel(d.device)))
const deviceSeries = computed(() => [
  { name: '点击次数', data: data.value.devices.map((d) => d.clicks) },
])

function deviceLabel(d) {
  return { mobile: '手机', desktop: '电脑', tablet: '平板' }[d] || d || '未知'
}

async function load() {
  loading.value = true
  try {
    data.value = await adminApi.dealClickStats(days.value)
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    loading.value = false
  }
}

function setDays(d) {
  days.value = d
  load()
}

onMounted(load)
</script>

<template>
  <div class="stats">
    <header class="head">
      <div>
        <h1>点击统计</h1>
        <p class="sub">每天各平台的点击次数与点击人数（按访客去重）</p>
      </div>
      <div class="head-actions">
        <el-radio-group :model-value="days" @change="setDays">
          <el-radio-button v-for="d in DAY_OPTIONS" :key="d" :value="d">近 {{ d }} 天</el-radio-button>
        </el-radio-group>
        <el-button :icon="Refresh" :loading="loading" @click="load">刷新</el-button>
      </div>
    </header>

    <div class="tiles">
      <div class="tile">
        <span class="tile-label">今日点击</span>
        <span class="tile-value num">{{ todayClicks }}</span>
      </div>
      <div class="tile">
        <span class="tile-label">今日点击人数</span>
        <span class="tile-value num">{{ todayVisitors }}</span>
      </div>
      <div class="tile">
        <span class="tile-label">近 {{ days }} 天点击</span>
        <span class="tile-value num">{{ rangeClicks }}</span>
      </div>
    </div>

    <section class="panel">
      <div class="panel-head">
        <h2>点击趋势</h2>
        <span class="panel-sub">近 {{ days }} 天 · 次数与人数</span>
      </div>
      <TrafficChart v-if="data.trend.length" type="line" :labels="trendLabels" :series="trendSeries" height="280px" />
      <el-empty v-else description="暂无数据" :image-size="60" />
    </section>

    <section class="panel">
      <div class="panel-head">
        <h2>今日各平台</h2>
        <span class="panel-sub">按点击次数排序</span>
      </div>
      <el-table :data="data.today" size="small" border empty-text="今天还没有点击">
        <el-table-column prop="platform" label="平台" min-width="160" />
        <el-table-column prop="clicks" label="点击次数" width="140" align="right" />
        <el-table-column prop="visitors" label="点击人数" width="140" align="right" />
      </el-table>
    </section>

    <div class="cols">
      <section class="panel">
        <div class="panel-head">
          <h2>设备分布</h2>
          <span class="panel-sub">按点击次数</span>
        </div>
        <TrafficChart
          v-if="data.devices.length"
          type="pie"
          :labels="deviceLabels"
          :series="deviceSeries"
          height="220px"
        />
        <el-empty v-else description="暂无数据" :image-size="60" />
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>Top IP</h2>
          <span class="panel-sub">点击最多的来源 IP</span>
        </div>
        <el-table :data="data.top_ips" size="small" border max-height="240" empty-text="暂无数据">
          <el-table-column prop="ip" label="IP" min-width="130" />
          <el-table-column prop="clicks" label="点击" width="90" align="right" />
          <el-table-column prop="visitors" label="人数" width="90" align="right" />
        </el-table>
      </section>
    </div>

    <section class="panel">
      <div class="panel-head">
        <h2>每日明细</h2>
        <span class="panel-sub">日期 · 平台 · 点击 · 人数</span>
      </div>
      <el-table v-loading="loading" :data="data.rows" size="small" border empty-text="暂无数据">
        <el-table-column prop="date" label="日期" width="140" />
        <el-table-column prop="platform" label="平台" min-width="160" />
        <el-table-column prop="clicks" label="点击次数" width="140" align="right" />
        <el-table-column prop="visitors" label="点击人数" width="140" align="right" />
      </el-table>
    </section>
  </div>
</template>

<style scoped>
.stats {
  width: 100%;
}

.head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-5);
  border-bottom: 2px solid var(--ink);
  padding-bottom: var(--space-3);
  margin-bottom: var(--space-4);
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

.head-actions {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.tiles {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: var(--space-3);
  margin-bottom: var(--space-5);
}

.tile {
  background: var(--admin-surface);
  border: 1px solid var(--line);
  border-top: 3px solid var(--deal);
  padding: var(--space-3) var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.tile-label {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.05em;
}

.tile-value {
  font-family: var(--font-num);
  font-size: var(--text-2xl);
  font-weight: 600;
  color: var(--ink);
}

.cols {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: var(--space-5);
}

@media (max-width: 1100px) {
  .cols {
    grid-template-columns: 1fr;
  }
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
</style>
