<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import 'element-plus/es/components/message/style/css'
import { Download, Refresh } from '@element-plus/icons-vue'
import { adminApi } from '../../api/admin'
import { money } from '../../utils/format'
import TrafficChart from '../../components/TrafficChart.vue'

const days = ref(30)
const loading = ref(false)
const syncing = ref(false)
const stats = ref({
  totals: { orders: 0, amount: 0, commission: 0, settled: 0 },
  by_platform: [],
  status: [],
  trend: [],
  last_sync: '',
})
const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = 20
const filters = reactive({ platform: '', status: '', keyword: '' })

const DAY_OPTIONS = [7, 14, 30]
const PLATFORM_OPTIONS = [
  { value: 'pdd', label: '多多进宝' },
  { value: 'taobao', label: '淘宝联盟' },
]
const STATUS_OPTIONS = [
  { value: 0, label: '未支付' },
  { value: 1, label: '已支付' },
  { value: 2, label: '已收货' },
  { value: 3, label: '审核成功' },
  { value: 4, label: '已结算' },
  { value: 5, label: '已取消' },
]

const trendLabels = computed(() => stats.value.trend.map((t) => t.date.slice(5)))
const orderSeries = computed(() => [
  { name: '订单数', data: stats.value.trend.map((t) => t.orders) },
])
const commissionSeries = computed(() => [
  {
    name: '预估佣金',
    data: stats.value.trend.map((t) => t.commission),
    color: '#B45309',
  },
])

async function loadStats() {
  stats.value = await adminApi.dealOrderStats(days.value)
}

async function loadRows() {
  const res = await adminApi.dealOrders({
    page: page.value,
    size,
    days: days.value,
    platform: filters.platform || undefined,
    status: filters.status === '' || filters.status === null ? undefined : filters.status,
    keyword: filters.keyword.trim() || undefined,
  })
  rows.value = res.items
  total.value = res.total
}

async function load() {
  loading.value = true
  try {
    await Promise.all([loadStats(), loadRows()])
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    loading.value = false
  }
}

function setDays(d) {
  days.value = d
  page.value = 1
  load()
}

function search() {
  page.value = 1
  loadRows()
}

async function syncOrders() {
  syncing.value = true
  try {
    const res = await adminApi.syncDealOrders()
    if (res.ok) {
      ElMessage.success(`同步完成：新增 ${res.new} 条，更新 ${res.updated} 条`)
      await load()
    } else {
      ElMessage.warning(res.error || '同步失败')
    }
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    syncing.value = false
  }
}

function fmt(v) {
  if (!v) return '—'
  return String(v).replace('T', ' ').slice(0, 16)
}

function platformLabel(p) {
  return { pdd: '拼多多', taobao: '淘宝联盟' }[p] || p || '—'
}

function statusMeta(row) {
  const text = row.status_text || ''
  if (row.status === 4 || text.includes('结算')) return [text || '已结算', 'success']
  if (row.status === 5) return [text || '已取消', 'danger']
  if (row.status === 0) return [text || '未支付', 'info']
  return [text || '进行中', 'warning']
}

onMounted(load)
</script>

<template>
  <div class="orders">
    <header class="head">
      <div>
        <h1>推广订单</h1>
        <p class="sub">多多进宝订单增量同步 · 付款金额与预估佣金</p>
      </div>
      <div class="head-actions">
        <el-radio-group :model-value="days" @change="setDays">
          <el-radio-button v-for="d in DAY_OPTIONS" :key="d" :value="d">
            近 {{ d }} 天
          </el-radio-button>
        </el-radio-group>
        <el-button type="primary" :icon="Download" :loading="syncing" @click="syncOrders">
          同步订单
        </el-button>
        <el-button :icon="Refresh" :loading="loading" @click="load">刷新</el-button>
      </div>
    </header>

    <p v-if="stats.last_sync" class="sync-note">
      上次同步 <span class="num">{{ fmt(stats.last_sync) }}</span>
    </p>

    <div class="tiles">
      <div class="tile">
        <span class="tile-label">订单数</span>
        <span class="tile-value num">{{ stats.totals.orders || 0 }}</span>
      </div>
      <div class="tile">
        <span class="tile-label">付款金额</span>
        <span class="tile-value num">¥{{ money(stats.totals.amount || 0) }}</span>
      </div>
      <div class="tile">
        <span class="tile-label">预估佣金</span>
        <span class="tile-value num">¥{{ money(stats.totals.commission || 0) }}</span>
      </div>
      <div class="tile">
        <span class="tile-label">已结算佣金</span>
        <span class="tile-value num">¥{{ money(stats.totals.settled || 0) }}</span>
      </div>
    </div>

    <div class="cols">
      <section class="panel">
        <div class="panel-head">
          <h2>订单趋势</h2>
          <span class="panel-sub">近 {{ days }} 天 · 单量</span>
        </div>
        <TrafficChart
          v-if="stats.trend.length"
          type="bar"
          :labels="trendLabels"
          :series="orderSeries"
          height="220px"
        />
        <el-empty v-else description="暂无数据" :image-size="60" />
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>佣金趋势</h2>
          <span class="panel-sub">近 {{ days }} 天 · 预估佣金</span>
        </div>
        <TrafficChart
          v-if="stats.trend.length"
          type="line"
          :labels="trendLabels"
          :series="commissionSeries"
          height="220px"
        />
        <el-empty v-else description="暂无数据" :image-size="60" />
      </section>
    </div>

    <section class="panel">
      <div class="panel-head">
        <h2>订单列表</h2>
        <span class="panel-sub">按付款时间排序</span>
      </div>
      <div class="filters">
        <el-select
          v-model="filters.platform"
          placeholder="平台"
          clearable
          style="width: 130px"
          @change="search"
        >
          <el-option
            v-for="o in PLATFORM_OPTIONS"
            :key="o.value"
            :label="o.label"
            :value="o.value"
          />
        </el-select>
        <el-select
          v-model="filters.status"
          placeholder="状态"
          clearable
          style="width: 130px"
          @change="search"
        >
          <el-option
            v-for="o in STATUS_OPTIONS"
            :key="o.value"
            :label="o.label"
            :value="o.value"
          />
        </el-select>
        <el-input
          v-model="filters.keyword"
          placeholder="订单号 / 商品名"
          clearable
          style="width: 220px"
          @keyup.enter="search"
        />
        <el-button type="primary" plain @click="search">查询</el-button>
      </div>

      <el-table
        v-loading="loading"
        :data="rows"
        border
        stripe
        empty-text="还没有订单，点右上角「同步订单」"
      >
        <el-table-column label="时间" width="130">
          <template #default="{ row }">{{ fmt(row.pay_time || row.order_time) }}</template>
        </el-table-column>
        <el-table-column label="平台" width="100">
          <template #default="{ row }">{{ platformLabel(row.platform) }}</template>
        </el-table-column>
        <el-table-column prop="goods_name" label="商品" min-width="220" show-overflow-tooltip />
        <el-table-column label="订单号" width="190">
          <template #default="{ row }">
            <span class="num order-id">{{ row.order_id }}</span>
          </template>
        </el-table-column>
        <el-table-column label="付款金额" width="110" align="right">
          <template #default="{ row }">¥{{ money(row.amount) }}</template>
        </el-table-column>
        <el-table-column label="预估佣金" width="110" align="right">
          <template #default="{ row }">
            <span class="commission">¥{{ money(row.commission) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="statusMeta(row)[1]" effect="plain" disable-transitions>
              {{ statusMeta(row)[0] }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          :page-size="size"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="loadRows"
        />
      </div>
    </section>

    <div class="cols">
      <section class="panel">
        <div class="panel-head">
          <h2>平台汇总</h2>
          <span class="panel-sub">近 {{ days }} 天</span>
        </div>
        <el-table :data="stats.by_platform" size="small" border empty-text="暂无数据">
          <el-table-column label="平台" min-width="120">
            <template #default="{ row }">{{ platformLabel(row.platform) }}</template>
          </el-table-column>
          <el-table-column prop="orders" label="订单" width="80" align="right" />
          <el-table-column label="金额" width="110" align="right">
            <template #default="{ row }">¥{{ money(row.amount) }}</template>
          </el-table-column>
          <el-table-column label="佣金" width="110" align="right">
            <template #default="{ row }">¥{{ money(row.commission) }}</template>
          </el-table-column>
        </el-table>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>状态分布</h2>
          <span class="panel-sub">近 {{ days }} 天</span>
        </div>
        <el-table :data="stats.status" size="small" border empty-text="暂无数据">
          <el-table-column prop="text" label="状态" min-width="120" />
          <el-table-column prop="orders" label="订单" width="80" align="right" />
          <el-table-column label="佣金" width="110" align="right">
            <template #default="{ row }">¥{{ money(row.commission) }}</template>
          </el-table-column>
        </el-table>
      </section>
    </div>
  </div>
</template>

<style scoped>
.orders {
  width: 100%;
}

.head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-5);
  border-bottom: 2px solid var(--ink);
  padding-bottom: var(--space-3);
  margin-bottom: var(--space-3);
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

.sync-note {
  margin: 0 0 var(--space-3);
  font-size: var(--text-xs);
  color: var(--ink-4);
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
  letter-spacing: 0.04em;
}

.tile-value {
  font-size: var(--text-xl);
  font-weight: 600;
  color: var(--ink);
}

.cols {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-4);
}

.panel {
  background: var(--admin-surface);
  border: 1px solid var(--line);
  padding: var(--space-3) var(--space-4);
  margin-bottom: var(--space-4);
}

.panel-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-3);
}

.panel-head h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-md);
  letter-spacing: 0.04em;
}

.panel-sub {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.filters {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
  margin-bottom: var(--space-3);
}

.order-id {
  font-size: var(--text-xs);
  color: var(--ink-3);
}

.commission {
  color: var(--deal);
  font-family: var(--font-num);
}

.pager {
  display: flex;
  justify-content: flex-end;
  padding-top: var(--space-3);
}

@media (max-width: 840px) {
  .cols {
    grid-template-columns: 1fr;
  }
}
</style>
