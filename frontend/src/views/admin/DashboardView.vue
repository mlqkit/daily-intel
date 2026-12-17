<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { Timer, TrendCharts, User, View } from '@element-plus/icons-vue'
import { adminApi } from '../../api/admin'
import TrafficChart from '../../components/TrafficChart.vue'
import StateBlock from '../../components/StateBlock.vue'

const state = reactive({
  loading: true,
  error: '',
  overview: null,
  trend: [],
  pages: [],
  sources: [],
  devices: { device: [], browser: [], os: [] },
  regions: [],
  realtime: { online: 0, points: [] },
  recent: [],
})

const days = ref(7)
const rangeOptions = [
  { label: '近 7 天', value: 7 },
  { label: '近 14 天', value: 14 },
  { label: '近 30 天', value: 30 },
]

const token = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

const trendLabels = computed(() => state.trend.map((p) => p.date.slice(5)))
const trendSeries = computed(() => [
  { name: '浏览量 PV', data: state.trend.map((p) => p.pv), color: token('--flash') || '#1e3d63' },
  { name: '访客 UV', data: state.trend.map((p) => p.uv), color: token('--gold') || '#856220' },
])

const pageLabels = computed(() => state.pages.map((p) => p.title))
const pageData = computed(() => state.pages.map((p) => p.views))

const sourceLabels = computed(() => state.sources.map((s) => s.label))
const sourceData = computed(() => state.sources.map((s) => s.views))

const deviceLabels = computed(() => {
  const map = { mobile: '手机', desktop: '电脑', tablet: '平板' }
  return state.devices.device.map((d) => map[d.name] || d.name)
})
const deviceData = computed(() => state.devices.device.map((d) => d.views))

const regionLabels = computed(() => state.regions.map((r) => r.province))
const regionData = computed(() => state.regions.map((r) => r.views))

const realtimeLabels = computed(() => state.realtime.points.map((p) => p.time))
const realtimeData = computed(() => state.realtime.points.map((p) => p.pv))

const kpis = computed(() => [
  { label: '今日浏览量', value: state.overview?.today.pv, note: 'PV', icon: View },
  { label: '今日访客', value: state.overview?.today.uv, note: 'UV', icon: User },
  { label: `近 ${days.value} 天浏览量`, value: state.overview?.last7.pv, note: 'PV', icon: TrendCharts },
  { label: '实时在线', value: state.realtime.online, note: '近 30 分钟', icon: Timer, live: true },
])

const num = (v) => (v ?? 0).toLocaleString('zh-CN')

const deviceMeta = (d) =>
  ({
    mobile: { label: '手机', type: 'warning' },
    tablet: { label: '平板', type: 'info' },
    desktop: { label: '电脑', type: 'success' },
  })[d] || { label: '电脑', type: 'info' }

const refHost = (r) =>
  r.referrer ? r.referrer.replace(/^https?:\/\//, '').split('/')[0] : '直接访问'

async function loadAll() {
  state.loading = true
  state.error = ''
  try {
    const [overview, trend, pages, sources, devices, regions, realtime, recent] =
      await Promise.all([
        adminApi.overview(),
        adminApi.trend(days.value),
        adminApi.topPages(days.value),
        adminApi.sources(days.value),
        adminApi.devices(days.value),
        adminApi.regions(days.value),
        adminApi.realtime(30),
        adminApi.recent(12),
      ])
    Object.assign(state, {
      overview,
      trend: trend.points,
      pages,
      sources,
      devices,
      regions,
      realtime,
      recent,
    })
  } catch (e) {
    state.error = e.message
  } finally {
    state.loading = false
  }
}

async function refreshRealtime() {
  try {
    state.realtime = await adminApi.realtime(30)
    state.recent = await adminApi.recent(12)
  } catch {
    /* 静默失败，不打断浏览 */
  }
}

let timer = null
onMounted(() => {
  loadAll()
  timer = setInterval(refreshRealtime, 30_000)
})
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <div class="dash adm-page tone-flash">
    <header class="adm-head">
      <div>
        <h1>流量总览</h1>
        <p class="sub">页面访问统计，时间按中国时区（Asia/Shanghai）分桶</p>
      </div>
      <el-radio-group v-model="days" class="ranges" aria-label="时间范围" @change="loadAll">
        <el-radio-button v-for="r in rangeOptions" :key="r.value" :value="r.value">
          {{ r.label }}
        </el-radio-button>
      </el-radio-group>
    </header>

    <StateBlock
      :loading="state.loading"
      :error="state.error"
      :empty="false"
      :rows="8"
      @retry="loadAll"
    >
      <!-- KPI -->
      <div class="adm-tiles">
        <div v-for="k in kpis" :key="k.label" class="adm-tile">
          <div class="kpi-top">
            <span class="adm-tile-label">{{ k.label }}</span>
            <el-icon class="kpi-ico" aria-hidden="true"><component :is="k.icon" /></el-icon>
          </div>
          <span class="num adm-tile-value" :class="{ live: k.live }">{{ num(k.value) }}</span>
          <span class="adm-tile-note">{{ k.note }}</span>
        </div>
      </div>

      <!-- 趋势 -->
      <section class="adm-panel" aria-labelledby="trend-t">
        <div class="adm-panel-head">
          <h2 id="trend-t">访问趋势</h2>
          <span class="adm-panel-sub">PV / UV 按天</span>
        </div>
        <TrafficChart
          v-if="trendLabels.length"
          type="line"
          :labels="trendLabels"
          :series="trendSeries"
          height="280px"
        />
        <el-empty v-else description="暂无趋势数据" :image-size="60" />
      </section>

      <div class="adm-grid-2">
        <section class="adm-panel" aria-labelledby="pages-t">
          <div class="adm-panel-head">
            <h2 id="pages-t">页面排行</h2>
            <span class="adm-panel-sub">浏览量</span>
          </div>
          <TrafficChart
            v-if="pageLabels.length"
            type="bar"
            horizontal
            :labels="pageLabels"
            :series="[{ name: '浏览量', data: pageData, color: token('--flash') || '#1F5FE0' }]"
            height="240px"
          />
          <el-empty v-else description="暂无页面数据" :image-size="60" />
        </section>

        <section class="adm-panel" aria-labelledby="src-t">
          <div class="adm-panel-head">
            <h2 id="src-t">访问来源</h2>
            <span class="adm-panel-sub">按域名</span>
          </div>
          <TrafficChart
            v-if="sourceLabels.length"
            type="bar"
            horizontal
            :labels="sourceLabels"
            :series="[{ name: '访问量', data: sourceData, color: token('--deal') || '#C22C54' }]"
            height="240px"
          />
          <el-empty v-else description="暂无来源数据" :image-size="60" />
        </section>
      </div>

      <div class="adm-grid-3">
        <section class="adm-panel" aria-labelledby="dev-t">
          <div class="adm-panel-head">
            <h2 id="dev-t">设备分布</h2>
          </div>
          <TrafficChart
            v-if="deviceLabels.length"
            type="pie"
            :labels="deviceLabels"
            :series="[{ data: deviceData }]"
            height="220px"
          />
          <el-empty v-else description="暂无设备数据" :image-size="60" />
        </section>

        <section class="adm-panel" aria-labelledby="reg-t">
          <div class="adm-panel-head">
            <h2 id="reg-t">地区分布</h2>
            <span class="adm-panel-sub">按省份</span>
          </div>
          <TrafficChart
            v-if="regionLabels.length"
            type="bar"
            horizontal
            :labels="regionLabels"
            :series="[{ name: '访问量', data: regionData, color: token('--oil') || '#0B7C6E' }]"
            height="220px"
          />
          <el-empty v-else description="暂无地区数据" :image-size="60" />
        </section>

        <section class="adm-panel" aria-labelledby="rt-t">
          <div class="adm-panel-head">
            <h2 id="rt-t">实时活跃</h2>
            <span class="adm-panel-sub">每 30 秒刷新</span>
          </div>
          <TrafficChart
            v-if="realtimeLabels.length"
            type="bar"
            :labels="realtimeLabels"
            :series="[{ name: '浏览量', data: realtimeData, color: token('--gold') || '#9A5F05' }]"
            height="220px"
          />
          <el-empty v-else description="暂无实时数据" :image-size="60" />
        </section>
      </div>

      <!-- 最近访问 -->
      <section class="adm-panel" aria-labelledby="recent-t">
        <div class="adm-panel-head">
          <h2 id="recent-t">最近访问</h2>
          <span class="adm-panel-sub">最新 12 条</span>
        </div>
        <el-table
          :data="state.recent"
          size="small"
          class="recent-table"
          empty-text="还没有访问记录，打开站点页面后即可看到"
        >
          <el-table-column label="时间" width="122">
            <template #default="{ row }">
              <span class="num time">{{ row.created_at.slice(5, 16) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="页面" min-width="180" show-overflow-tooltip>
            <template #default="{ row }">{{ row.title || row.path }}</template>
          </el-table-column>
          <el-table-column label="地区" width="96">
            <template #default="{ row }">{{ row.province || '—' }}</template>
          </el-table-column>
          <el-table-column label="设备" width="92">
            <template #default="{ row }">
              <el-tag size="small" effect="plain" disable-transitions :type="deviceMeta(row.device).type">
                {{ deviceMeta(row.device).label }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="browser" label="浏览器" width="112" />
          <el-table-column label="来源" min-width="170" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="ref">{{ refHost(row) }}</span>
            </template>
          </el-table-column>
        </el-table>
      </section>
    </StateBlock>
  </div>
</template>

<style scoped>
.dash {
  width: 100%;
}

.ranges {
  padding-bottom: 2px;
}

.kpi-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  margin-bottom: var(--space-1);
}

.kpi-ico {
  font-size: 15px;
  color: var(--ink-4);
}

.recent-table {
  font-size: var(--text-sm);
}

.time {
  font-size: var(--text-sm);
  color: var(--ink-3);
  white-space: nowrap;
}

.ref {
  color: var(--ink-4);
}

:deep(.el-empty) {
  padding: var(--space-4) 0;
}
</style>
