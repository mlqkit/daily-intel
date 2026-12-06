<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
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

const trendLabels = computed(() => state.trend.map((p) => p.date.slice(5)))
const trendSeries = computed(() => [
  { name: '浏览量 PV', data: state.trend.map((p) => p.pv), color: '#1e3d63' },
  { name: '访客 UV', data: state.trend.map((p) => p.uv), color: '#856220' },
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

const num = (v) => (v ?? 0).toLocaleString('zh-CN')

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

function pickRange(value) {
  days.value = value
  loadAll()
}
</script>

<template>
  <div class="dash">
    <header class="head">
      <div>
        <h1>流量总览</h1>
        <p class="sub">页面访问统计，时间按中国时区（Asia/Shanghai）分桶</p>
      </div>
      <div class="ranges" role="group" aria-label="时间范围">
        <button
          v-for="r in rangeOptions"
          :key="r.value"
          type="button"
          class="range"
          :class="{ on: days === r.value }"
          @click="pickRange(r.value)"
        >
          {{ r.label }}
        </button>
      </div>
    </header>

    <StateBlock
      :loading="state.loading"
      :error="state.error"
      :empty="false"
      :rows="8"
      @retry="loadAll"
    >
      <!-- KPI -->
      <div class="kpis">
        <div class="kpi">
          <span class="kpi-label">今日浏览量</span>
          <span class="num kpi-value">{{ num(state.overview?.today.pv) }}</span>
          <span class="kpi-note">PV</span>
        </div>
        <div class="kpi">
          <span class="kpi-label">今日访客</span>
          <span class="num kpi-value">{{ num(state.overview?.today.uv) }}</span>
          <span class="kpi-note">UV</span>
        </div>
        <div class="kpi">
          <span class="kpi-label">近 {{ days }} 天浏览量</span>
          <span class="num kpi-value">{{ num(state.overview?.last7.pv) }}</span>
          <span class="kpi-note">PV</span>
        </div>
        <div class="kpi">
          <span class="kpi-label">实时在线</span>
          <span class="num kpi-value live">{{ num(state.realtime.online) }}</span>
          <span class="kpi-note">近 30 分钟</span>
        </div>
      </div>

      <!-- 趋势 -->
      <section class="panel" aria-labelledby="trend-t">
        <div class="panel-head">
          <h2 id="trend-t">访问趋势</h2>
          <span class="panel-sub">PV / UV 按天</span>
        </div>
        <TrafficChart type="line" :labels="trendLabels" :series="trendSeries" height="280px" />
      </section>

      <div class="grid-2">
        <section class="panel" aria-labelledby="pages-t">
          <div class="panel-head">
            <h2 id="pages-t">页面排行</h2>
            <span class="panel-sub">浏览量</span>
          </div>
          <TrafficChart
            type="bar"
            horizontal
            :labels="pageLabels"
            :series="[{ name: '浏览量', data: pageData, color: '#1e3d63' }]"
            height="240px"
          />
        </section>

        <section class="panel" aria-labelledby="src-t">
          <div class="panel-head">
            <h2 id="src-t">访问来源</h2>
            <span class="panel-sub">按域名</span>
          </div>
          <TrafficChart
            type="bar"
            horizontal
            :labels="sourceLabels"
            :series="[{ name: '访问量', data: sourceData, color: '#8c3f4c' }]"
            height="240px"
          />
        </section>
      </div>

      <div class="grid-3">
        <section class="panel" aria-labelledby="dev-t">
          <div class="panel-head">
            <h2 id="dev-t">设备分布</h2>
          </div>
          <TrafficChart type="pie" :labels="deviceLabels" :series="[{ data: deviceData }]" height="220px" />
        </section>

        <section class="panel" aria-labelledby="reg-t">
          <div class="panel-head">
            <h2 id="reg-t">地区分布</h2>
            <span class="panel-sub">按省份</span>
          </div>
          <TrafficChart
            type="bar"
            horizontal
            :labels="regionLabels"
            :series="[{ name: '访问量', data: regionData, color: '#1f615c' }]"
            height="220px"
          />
        </section>

        <section class="panel" aria-labelledby="rt-t">
          <div class="panel-head">
            <h2 id="rt-t">实时活跃</h2>
            <span class="panel-sub">每 30 秒刷新</span>
          </div>
          <TrafficChart
            type="bar"
            :labels="realtimeLabels"
            :series="[{ name: '浏览量', data: realtimeData, color: '#856220' }]"
            height="220px"
          />
        </section>
      </div>

      <!-- 最近访问 -->
      <section class="panel" aria-labelledby="recent-t">
        <div class="panel-head">
          <h2 id="recent-t">最近访问</h2>
          <span class="panel-sub">最新 12 条</span>
        </div>
        <div class="table-wrap">
          <table class="recent-table">
            <thead>
              <tr>
                <th scope="col">时间</th>
                <th scope="col">页面</th>
                <th scope="col">地区</th>
                <th scope="col">设备</th>
                <th scope="col">浏览器</th>
                <th scope="col">来源</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(r, i) in state.recent" :key="i">
                <td class="num">{{ r.created_at.slice(5, 16) }}</td>
                <td>{{ r.title || r.path }}</td>
                <td>{{ r.province || '—' }}</td>
                <td>{{ r.device === 'mobile' ? '手机' : r.device === 'tablet' ? '平板' : '电脑' }}</td>
                <td>{{ r.browser }}</td>
                <td class="ref">{{ r.referrer ? r.referrer.replace(/^https?:\/\//, '').split('/')[0] : '直接访问' }}</td>
              </tr>
              <tr v-if="!state.recent.length">
                <td colspan="6" class="empty">还没有访问记录，打开站点页面后即可看到</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </StateBlock>
  </div>
</template>

<style scoped>
.dash {
  max-width: 1180px;
}

.head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  border-bottom: 2px solid var(--ink);
  padding-bottom: 14px;
  margin-bottom: 22px;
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

.ranges {
  display: flex;
  gap: 4px;
}

.range {
  padding: 5px 13px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--ink-3);
  font-size: 12.5px;
  border-radius: 2px;
  cursor: pointer;
}

.range:hover {
  color: var(--ink);
}

.range.on {
  border-color: var(--ink);
  color: var(--ink);
}

.kpis {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1px;
  background: var(--line);
  border: 1px solid var(--line);
  margin-bottom: 24px;
}

.kpi {
  background: var(--paper-2);
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.kpi-label {
  font-size: 11.5px;
  color: var(--ink-4);
  letter-spacing: 0.04em;
}

.kpi-value {
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -0.01em;
}

.kpi-value.live {
  color: var(--down);
}

.kpi-note {
  font-size: 10.5px;
  color: var(--ink-4);
}

.panel {
  background: var(--paper-2);
  border: 1px solid var(--line);
  padding: 16px 18px 12px;
  margin-bottom: 20px;
  min-width: 0;
}

.panel-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 10px;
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

.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}

.table-wrap {
  overflow-x: auto;
}

.recent-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
  min-width: 620px;
}

.recent-table th {
  text-align: left;
  font-weight: 500;
  font-size: 11px;
  color: var(--ink-4);
  letter-spacing: 0.04em;
  padding: 8px 10px;
  border-bottom: 1px solid var(--line);
  white-space: nowrap;
}

.recent-table td {
  padding: 8px 10px;
  border-bottom: 1px solid var(--line-soft);
  color: var(--ink-2);
}

.recent-table tbody tr:hover {
  background: var(--paper-2);
}

.recent-table .ref {
  color: var(--ink-4);
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.empty {
  text-align: center !important;
  color: var(--ink-4) !important;
  padding: 26px 10px !important;
}

@media (max-width: 1080px) {
  .grid-3 {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 760px) {
  .kpis {
    grid-template-columns: 1fr 1fr;
  }
  .grid-2,
  .grid-3 {
    grid-template-columns: 1fr;
  }
  .kpi-value {
    font-size: 25px;
  }
}
</style>
