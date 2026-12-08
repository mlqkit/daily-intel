<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { api } from '../api'
import { money } from '../utils/format'
import PriceDelta from '../components/PriceDelta.vue'
import TrendChart from '../components/TrendChart.vue'
import StateBlock from '../components/StateBlock.vue'

const quotes = reactive({ loading: true, error: '', items: [] })
const kline = reactive({ loading: true, error: '', points: [] })
const cn = reactive({ loading: true, error: '', data: null })
const cnKline = reactive({ loading: true, error: '', points: [] })
const cnIntraday = reactive({ loading: true, error: '', points: [], lastBar: '' })
const range = ref(120)
const cnDays = ref(30)
const activeBank = ref('')
const cnMode = ref('intraday') // intraday | daily

const banks = computed(() => cn.data?.banks || [])
const activeBankInfo = computed(
  () => banks.value.find((b) => b.code === activeBank.value) || banks.value[0] || null,
)

// 报价时间距今超过 1 小时视为休市（银行账户金周末不交易）
const marketClosed = computed(() => {
  const qt = activeBankInfo.value?.quote_time
  if (!qt) return false
  const t = new Date(qt.replace(' ', 'T')).getTime()
  return Date.now() - t > 60 * 60 * 1000
})

const intradayPoints = computed(() =>
  cnIntraday.points.map((p) => ({ date: p.date, open: p.close, high: p.high, low: p.low, close: p.close })),
)

const CN_RANGES = [
  { label: '近 1 月', value: 30 },
  { label: '近 3 月', value: 60 },
]

const cnVisible = computed(() => {
  if (cnMode.value === 'intraday') return intradayPoints.value
  return cnKline.points.slice(-cnDays.value)
})

const cnStats = computed(() => {
  const pts = cnVisible.value
  if (!pts.length) return null
  const closes = pts.map((p) => p.close)
  const first = closes[0]
  const last = closes[closes.length - 1]
  return {
    high: Math.max(...pts.map((p) => p.high)),
    low: Math.min(...pts.map((p) => p.low)),
    change: last - first,
    pct: first ? ((last - first) / first) * 100 : 0,
  }
})

const RANGES = [
  { label: '近 1 月', value: 22 },
  { label: '近 3 月', value: 66 },
  { label: '近半年', value: 120 },
  { label: '近 1 年', value: 250 },
]

const gold = computed(() => quotes.items.find((q) => q.symbol === 'hf_XAU'))
const shGold = computed(() => quotes.items.find((q) => q.symbol === 'nf_AU0'))
const visible = computed(() => kline.points.slice(-range.value))

const stats = computed(() => {
  const pts = visible.value
  if (!pts.length) return null
  const closes = pts.map((p) => p.close)
  const first = closes[0]
  const last = closes[closes.length - 1]
  return {
    high: Math.max(...pts.map((p) => p.high)),
    low: Math.min(...pts.map((p) => p.low)),
    periodChange: last - first,
    periodPct: first ? ((last - first) / first) * 100 : 0,
  }
})

async function loadQuotes() {
  quotes.loading = true
  quotes.error = ''
  try {
    quotes.items = await api.quotes()
  } catch (e) {
    quotes.error = e.message
  } finally {
    quotes.loading = false
  }
}

async function loadKline() {
  kline.loading = true
  kline.error = ''
  try {
    const res = await api.kline('XAU', 250)
    kline.points = res.points
  } catch (e) {
    kline.error = e.message
  } finally {
    kline.loading = false
  }
}

async function loadCn() {
  cn.loading = true
  cn.error = ''
  try {
    cn.data = await api.goldCn()
    if (!activeBank.value && cn.data?.banks?.length) {
      activeBank.value = cn.data.banks[0].code
    }
  } catch (e) {
    cn.error = e.message
  } finally {
    cn.loading = false
  }
}

async function loadCnKline() {
  cnKline.loading = true
  cnKline.error = ''
  try {
    const res = await api.goldCnKline(60, activeBank.value || undefined)
    cnKline.points = res.points
  } catch (e) {
    cnKline.error = e.message
  } finally {
    cnKline.loading = false
  }
}

async function loadCnIntraday() {
  cnIntraday.loading = true
  cnIntraday.error = ''
  try {
    const res = await api.goldCnIntraday(activeBank.value || undefined, 400)
    cnIntraday.points = res.points
    cnIntraday.lastBar = res.last_bar
  } catch (e) {
    cnIntraday.error = e.message
  } finally {
    cnIntraday.loading = false
  }
}

function pickBank(code) {
  if (activeBank.value === code) return
  activeBank.value = code
  loadCnKline()
  loadCnIntraday()
}

function setMode(mode) {
  cnMode.value = mode
}

onMounted(() => {
  loadQuotes()
  loadKline()
  loadCn()
  loadCnKline()
  loadCnIntraday()
})

watch(range, () => {
  /* 数据已全量加载，切换区间仅重绘 */
})
</script>

<template>
  <div class="shell page">
    <header class="page-head">
      <p class="kicker">今日黄金</p>
      <h1>金价与走势</h1>
      <p class="lede">
        国际看伦敦金现货与沪金主力，国内看品牌首饰金与银行纸黄金。单位分别为美元/盎司与元/克。
      </p>
    </header>

    <StateBlock
      :loading="quotes.loading"
      :error="quotes.error"
      :empty="!quotes.items.length"
      empty-text="行情正在采集"
      :rows="3"
      @retry="loadQuotes"
    >
      <div class="quote-band">
        <div class="primary">
          <span class="label">伦敦金现货</span>
          <div class="figure">
            <span class="num value">{{ gold ? money(gold.price) : '—' }}</span>
            <span class="unit">美元/盎司</span>
          </div>
          <PriceDelta
            v-if="gold"
            :value="gold.change"
            :pct="gold.change_pct"
            size="lg"
          />
          <p v-if="gold" class="stamp">行情时间 {{ gold.quote_time }}</p>
        </div>

        <dl class="facts">
          <div class="fact">
            <dt>日内最高</dt>
            <dd class="num">{{ gold ? money(gold.high) : '—' }}</dd>
          </div>
          <div class="fact">
            <dt>日内最低</dt>
            <dd class="num">{{ gold ? money(gold.low) : '—' }}</dd>
          </div>
          <div class="fact">
            <dt>昨收</dt>
            <dd class="num">{{ gold ? money(gold.prev_close) : '—' }}</dd>
          </div>
          <div class="fact">
            <dt>沪金主力</dt>
            <dd class="num">
              {{ shGold ? money(shGold.price) : '—' }}
              <small>元/克</small>
            </dd>
          </div>
        </dl>
      </div>
    </StateBlock>

    <!-- 国内金价 -->
    <section class="cn-section" aria-labelledby="cn-title">
      <div class="section-head">
        <h2 id="cn-title">国内金价</h2>
        <span class="sub">元/克 · 品牌首饰金与银行</span>
      </div>

      <StateBlock
        :loading="cn.loading"
        :error="cn.error"
        :empty="!cn.data?.jewelry?.length && !cn.data?.banks?.length"
        empty-text="国内金价正在采集"
        :rows="4"
        @retry="loadCn"
      >
        <div v-if="cn.data" class="cn-body">
          <div class="cn-summary">
            <div class="sum-item">
              <span class="sum-label">品牌均价</span>
              <span class="num sum-value">{{ money(cn.data.jewelry_avg) }}</span>
              <span class="sum-unit">元/克</span>
            </div>
            <div class="sum-item">
              <span class="sum-label">主流区间</span>
              <span class="num sum-value small">
                {{ money(cn.data.jewelry_low) }} – {{ money(cn.data.jewelry_high) }}
              </span>
              <span class="sum-unit">元/克</span>
            </div>
            <div class="sum-item">
              <span class="sum-label">覆盖品牌</span>
              <span class="num sum-value small">{{ cn.data.jewelry.length }} 家</span>
            </div>
          </div>

          <div class="cn-grid">
            <div v-for="b in cn.data.jewelry" :key="b.code" class="brand">
              <span class="brand-name">{{ b.name }}</span>
              <span class="num brand-price">{{ money(b.price) }}</span>
              <span
                v-if="b.change"
                class="num brand-delta"
                :class="b.change > 0 ? 'up' : b.change < 0 ? 'down' : ''"
              >
                {{ b.change > 0 ? '+' : '−' }}{{ money(Math.abs(b.change)) }}
                <template v-if="b.change_pct">（{{ Math.abs(b.change_pct).toFixed(2) }}%）</template>
              </span>
              <span v-else class="brand-delta muted">—</span>
            </div>
          </div>

          <div v-if="banks.length" class="bank-block">
            <div class="bank-head">
              <h3>四大行账户金 / 积存金</h3>
              <span class="bank-hint">点银行卡片查看该行走势</span>
            </div>

            <div class="bank-cards">
              <button
                v-for="b in banks"
                :key="b.code"
                type="button"
                class="bank-card"
                :class="{ on: activeBank === b.code }"
                :aria-pressed="activeBank === b.code"
                @click="pickBank(b.code)"
              >
                <span class="bc-top">
                  <span class="bc-name">{{ b.name }}</span>
                  <span class="bc-product">{{ b.product }}</span>
                </span>
                <span class="bc-prices">
                  <span class="bc-item">
                    <span class="bc-label">买入</span>
                    <span class="num bc-buy">{{ money(b.buy) }}</span>
                  </span>
                  <span class="bc-item">
                    <span class="bc-label">卖出</span>
                    <span class="num bc-sell">
                      {{ money(b.sell) }}
                      <em v-if="b.sell_estimated" class="est" title="估算值">估</em>
                    </span>
                  </span>
                </span>
                <span class="bc-foot">
                  <span class="bc-spread">价差 {{ money(b.buy - b.sell) }}</span>
                  <span
                    class="num bc-change"
                    :class="b.change > 0 ? 'up' : b.change < 0 ? 'down' : 'flat'"
                  >
                    <template v-if="b.change">
                      {{ b.change > 0 ? '+' : '−' }}{{ money(Math.abs(b.change)) }}
                    </template>
                    <template v-else>—</template>
                  </span>
                </span>
                <span v-if="b.quote_time" class="bc-time">更新于 {{ b.quote_time.slice(5, 16) }}</span>
                <span v-if="b.fee_note" class="bc-fee">{{ b.fee_note }}</span>
              </button>
            </div>

            <p class="bank-note">
              单位：元/克。买入价为银行卖出给你的成交价，卖出价为你卖回银行的成交价，两者之差即点差成本。
              行情每 3 分钟刷新；银行账户金与国际金价周末休市，休市期间显示最近收盘价。
            </p>
          </div>

          <p class="cn-note">
            首饰金含工费与品牌溢价，通常比上海黄金交易所原料价高 300 元以上；银行账户金接近原料价，适合看趋势和定投。价格由各品牌每日更新，仅供参考。
          </p>
        </div>
      </StateBlock>
    </section>

    <!-- 国内金价走势 -->
    <section class="cn-chart-section" aria-labelledby="cn-trend-title">
      <div class="section-head">
        <h2 id="cn-trend-title">{{ activeBankInfo?.name || '银行' }}金价走势</h2>
        <span class="sub">元/克 · {{ activeBankInfo?.product || '账户金' }}</span>
        <div class="mode-switch" role="group" aria-label="图表类型">
          <button
            type="button"
            class="mode"
            :class="{ on: cnMode === 'intraday' }"
            @click="setMode('intraday')"
          >
            分时
          </button>
          <button
            type="button"
            class="mode"
            :class="{ on: cnMode === 'daily' }"
            @click="setMode('daily')"
          >
            日线
          </button>
        </div>
        <div v-if="cnMode === 'daily'" class="ranges" role="group" aria-label="时间区间">
          <button
            v-for="r in CN_RANGES"
            :key="r.value"
            type="button"
            class="range"
            :class="{ on: cnDays === r.value }"
            @click="cnDays = r.value"
          >
            {{ r.label }}
          </button>
        </div>
      </div>

      <div v-if="banks.length" class="bank-tabs" role="tablist" aria-label="切换银行">
        <button
          v-for="b in banks"
          :key="b.code"
          type="button"
          role="tab"
          class="bank-tab"
          :class="{ on: activeBank === b.code }"
          :aria-selected="activeBank === b.code"
          @click="pickBank(b.code)"
        >
          {{ b.name }}
        </button>
      </div>

      <div v-if="activeBankInfo?.quote_time" class="quote-status">
        <span class="qs-time">
          最新报价 {{ activeBankInfo.quote_time }}
          <template v-if="cnMode === 'intraday' && cnIntraday.lastBar">
            · 分时截至 {{ cnIntraday.lastBar.slice(5) }}
          </template>
        </span>
        <span v-if="marketClosed" class="qs-closed">休市中</span>
        <span v-else class="qs-live">交易中</span>
      </div>

      <p v-if="marketClosed" class="closed-note">
        银行账户金与国际金价周末休市（周六、周日不交易），页面显示的是最近一个交易日的收盘报价与分时。
        周一开盘后会自动恢复实时更新。
      </p>

      <StateBlock
        :loading="cnMode === 'intraday' ? cnIntraday.loading : cnKline.loading"
        :error="cnMode === 'intraday' ? cnIntraday.error : cnKline.error"
        :empty="!cnVisible.length"
        :empty-text="cnMode === 'intraday' ? '该银行分时正在采集' : '该银行历史正在采集'"
        :rows="5"
        @retry="cnMode === 'intraday' ? loadCnIntraday() : loadCnKline()"
      >
        <div v-if="cnStats" class="chart-stats">
          <div class="stat">
            <span class="stat-label">{{ cnMode === 'intraday' ? '分时最高' : '区间最高' }}</span>
            <span class="num stat-value">{{ money(cnStats.high) }}</span>
          </div>
          <div class="stat">
            <span class="stat-label">{{ cnMode === 'intraday' ? '分时最低' : '区间最低' }}</span>
            <span class="num stat-value">{{ money(cnStats.low) }}</span>
          </div>
          <div class="stat">
            <span class="stat-label">{{ cnMode === 'intraday' ? '分时涨跌' : '区间涨跌' }}</span>
            <span class="num stat-value" :class="cnStats.change >= 0 ? 'up' : 'down'">
              {{ cnStats.change >= 0 ? '+' : '−' }}{{ money(Math.abs(cnStats.change)) }}
              <small>({{ cnStats.pct >= 0 ? '+' : '−' }}{{ Math.abs(cnStats.pct).toFixed(2) }}%)</small>
            </span>
          </div>
          <div v-if="activeBankInfo" class="stat">
            <span class="stat-label">当前买入 / 卖出</span>
            <span class="num stat-value">
              {{ money(activeBankInfo.buy) }}
              <small>/ {{ money(activeBankInfo.sell) }}</small>
            </span>
          </div>
        </div>

        <TrendChart :points="cnVisible" color="#B45309" unit="元/克" height="320px" />
      </StateBlock>
    </section>

    <section class="chart-section" aria-labelledby="trend-title">
      <div class="section-head">
        <h2 id="trend-title">伦敦金日线</h2>
        <span class="sub">美元/盎司</span>
        <div class="ranges" role="group" aria-label="时间区间">
          <button
            v-for="r in RANGES"
            :key="r.value"
            type="button"
            class="range"
            :class="{ on: range === r.value }"
            @click="range = r.value"
          >
            {{ r.label }}
          </button>
        </div>
      </div>

      <StateBlock
        :loading="kline.loading"
        :error="kline.error"
        :empty="!kline.points.length"
        empty-text="历史行情正在采集"
        :rows="5"
        @retry="loadKline"
      >
        <div v-if="stats" class="chart-stats">
          <div class="stat">
            <span class="stat-label">区间最高</span>
            <span class="num stat-value">{{ money(stats.high) }}</span>
          </div>
          <div class="stat">
            <span class="stat-label">区间最低</span>
            <span class="num stat-value">{{ money(stats.low) }}</span>
          </div>
          <div class="stat">
            <span class="stat-label">区间涨跌</span>
            <span class="num stat-value" :class="stats.periodChange >= 0 ? 'up' : 'down'">
              {{ stats.periodChange >= 0 ? '+' : '−' }}{{ money(Math.abs(stats.periodChange)) }}
              <small>({{ stats.periodPct >= 0 ? '+' : '−' }}{{ Math.abs(stats.periodPct).toFixed(2) }}%)</small>
            </span>
          </div>
        </div>

        <TrendChart :points="visible" color="#B45309" unit="美元/盎司" height="380px" />
      </StateBlock>
    </section>

    <section class="explain" aria-label="说明">
      <h3>怎么读这页</h3>
      <p>
        伦敦金是全球定价基准，沪金主力反映上海期货交易所人民币计价合约。国内品牌首饰金在原料价上叠加了工费与品牌溢价，因此普遍在 1100 元/克以上；银行纸黄金最接近原料价，适合判断趋势。同一块金子，渠道不同价差可能超过 300 元/克，买首饰看重款式，做投资看纸黄金。
      </p>
    </section>
  </div>
</template>

<style scoped>
.page {
  padding-top: var(--space-6);
}

.page-head {
  border-bottom: 3px solid var(--gold);
  padding-bottom: var(--space-4);
  margin-bottom: var(--space-6);
}

.page-head .kicker {
  color: var(--gold);
}

.page-head .lede {
  max-width: 52ch;
}

.quote-band {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: var(--gap);
  align-items: end;
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--line);
}

.label {
  font-size: var(--text-sm);
  color: var(--ink-4);
  letter-spacing: 0.08em;
}

.figure {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  margin: var(--space-2) 0 var(--space-2);
}

.value {
  font-family: var(--font-display);
  font-size: clamp(42px, 7vw, 66px);
  font-weight: 700;
  line-height: 1;
  letter-spacing: -0.02em;
}

.unit {
  font-size: var(--text-sm);
  color: var(--ink-4);
}

.stamp {
  margin: var(--space-2) 0 0;
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(120px, auto));
  gap: 1px;
  margin: 0;
  background: var(--line);
  border: 1px solid var(--line);
}

.fact {
  background: var(--paper-2);
  padding: var(--space-3) var(--space-4);
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.fact dt {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.04em;
}

.fact dd {
  margin: 0;
  font-size: var(--text-lg);
  font-weight: 600;
}

.fact small {
  font-size: var(--text-xs);
  font-weight: 400;
  color: var(--ink-4);
  margin-left: 2px;
}

.chart-section {
  margin-top: var(--space-7);
}

/* ---------- 国内金价 ---------- */
.cn-section {
  margin-top: var(--space-7);
}

.cn-body {
  padding-top: 2px;
}

.cn-summary {
  display: flex;
  flex-wrap: wrap;
  gap: var(--gap);
  padding-bottom: var(--space-5);
  border-bottom: 1px solid var(--line);
}

.sum-item {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
}

.sum-label {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.04em;
}

.sum-value {
  font-family: var(--font-display);
  font-size: var(--text-3xl);
  font-weight: 700;
  line-height: 1.1;
}

.sum-value.small {
  font-size: var(--text-lg);
}

.sum-unit {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.cn-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 1px;
  background: var(--paper-2);
  border: 1px solid var(--line);
  margin-top: var(--space-5);
}

.brand {
  background: var(--paper-2);
  padding: var(--space-3) var(--space-4);
  display: flex;
  flex-direction: column;
  gap: 2px;
  box-shadow: 0 0 0 1px var(--line);
}

.brand-name {
  font-size: var(--text-xs);
  color: var(--ink-3);
}

.brand-price {
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  font-weight: 700;
  line-height: 1.2;
}

.brand-delta {
  font-size: var(--text-xs);
}

.brand-delta.up {
  color: var(--up);
}

.brand-delta.down {
  color: var(--down);
}

.brand-delta.muted {
  color: var(--ink-4);
}

/* 四大行卡片 */
.bank-block {
  margin-top: var(--space-5);
  background: var(--paper-2);
  border: 1px solid var(--line);
  border-left: 2px solid var(--oil);
  padding: var(--space-4) var(--space-4);
}

.bank-head {
  display: flex;
  align-items: baseline;
  gap: var(--space-3);
  flex-wrap: wrap;
  margin-bottom: var(--space-3);
}

.bank-head h3 {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-md);
  letter-spacing: 0.06em;
}

.bank-hint {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.bank-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-2);
}

.bank-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3) var(--space-3);
  border: 1px solid var(--line);
  background: var(--paper-2);
  border-radius: var(--radius);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s;
}

.bank-card:hover {
  border-color: var(--ink-3);
}

.bank-card.on {
  border-color: var(--ink);
  box-shadow: inset 0 0 0 1px var(--ink);
}

.bc-top {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.bc-name {
  font-family: var(--font-display);
  font-size: var(--text-lg);
  font-weight: 700;
  letter-spacing: 0.04em;
}

.bc-product {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.bc-prices {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-2);
}

.bc-item {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.bc-label {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.04em;
}

.bc-buy {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--ink);
  line-height: 1.15;
}

.bc-sell {
  font-size: var(--text-lg);
  color: var(--ink-2);
  line-height: 1.3;
}

.est {
  display: inline-block;
  margin-left: 2px;
  padding: 0 3px;
  font-style: normal;
  font-size: 9px;
  color: var(--ink-4);
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  vertical-align: 2px;
}

.bc-foot {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-2);
  padding-top: var(--space-2);
  border-top: 1px dotted var(--line);
}

.bc-spread {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.bc-change {
  font-size: var(--text-sm);
}

.bc-change.up {
  color: var(--up);
}

.bc-change.down {
  color: var(--down);
}

.bc-change.flat {
  color: var(--ink-4);
}

.bc-fee {
  font-size: var(--text-xs);
  line-height: 1.5;
  color: var(--ink-4);
}

.bank-note {
  margin: var(--space-3) 0 0;
  font-size: var(--text-xs);
  color: var(--ink-4);
  line-height: 1.7;
}

.cn-chart-section {
  margin-top: var(--space-7);
}

/* 三种切换控件统一为下划线 tab 风格 */
.bank-tabs {
  display: flex;
  gap: var(--space-1);
  margin-bottom: var(--space-4);
  flex-wrap: wrap;
  border-bottom: 1px solid var(--line);
}

.bank-tab {
  padding: var(--space-2) var(--space-3);
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--ink-3);
  font-size: var(--text-sm);
  cursor: pointer;
  transition: color 0.15s, border-color 0.15s;
  margin-bottom: -1px;
}

.bank-tab:hover {
  color: var(--ink);
}

.bank-tab.on {
  color: var(--ink);
  border-bottom-color: var(--gold);
  font-weight: 600;
}

.mode-switch {
  margin-left: auto;
  display: flex;
  gap: var(--space-1);
}

.mode {
  padding: var(--space-1) var(--space-3);
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--ink-3);
  font-size: var(--text-sm);
  cursor: pointer;
  transition: color 0.15s, border-color 0.15s;
}

.mode:hover {
  color: var(--ink);
}

.mode.on {
  color: var(--ink);
  border-bottom-color: var(--gold);
  font-weight: 600;
}

.mode-switch + .ranges {
  margin-left: var(--space-4);
}

.quote-status {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-3);
  font-size: var(--text-xs);
  color: var(--ink-4);
  flex-wrap: wrap;
}

.qs-time {
  font-family: var(--font-num);
}

.qs-live,
.qs-closed {
  padding: 1px var(--space-2);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  letter-spacing: 0.04em;
}

.qs-live {
  background: var(--tint-ok);
  color: var(--down);
}

.qs-closed {
  background: var(--tint-muted);
  color: var(--ink-3);
}

.closed-note {
  margin: 0 0 var(--space-4);
  padding: var(--space-2) var(--space-3);
  background: var(--tint-warn);
  border-left: 2px solid var(--gold);
  font-size: var(--text-sm);
  line-height: 1.7;
  color: var(--ink-2);
}

.bc-time {
  font-size: var(--text-xs);
  color: var(--ink-4);
  font-family: var(--font-num);
}

.cn-note {
  margin: var(--space-4) 0 0;
  font-size: var(--text-xs);
  line-height: 1.75;
  color: var(--ink-4);
  max-width: 76ch;
}

.ranges {
  margin-left: auto;
  display: flex;
  gap: var(--space-1);
}

.range {
  padding: var(--space-1) var(--space-3);
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--ink-3);
  font-size: var(--text-sm);
  cursor: pointer;
  transition: color 0.15s, border-color 0.15s;
}

.range:hover {
  color: var(--ink);
}

.range.on {
  color: var(--ink);
  border-bottom-color: var(--gold);
  font-weight: 600;
}

.chart-stats {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-6);
  padding: var(--space-1) 0 var(--space-4);
}

.stat {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-label {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.05em;
}

.stat-value {
  font-size: var(--text-xl);
  font-weight: 600;
}

.stat-value small {
  font-size: var(--text-xs);
  font-weight: 400;
}

.stat-value.up {
  color: var(--up);
}

.stat-value.down {
  color: var(--down);
}

.explain {
  margin-top: var(--space-7);
  padding: var(--space-5) var(--space-6);
  background: var(--paper-2);
  border-left: 3px solid var(--gold);
  max-width: 72ch;
}

.explain h3 {
  margin: 0 0 var(--space-2);
  font-family: var(--font-display);
  font-size: var(--text-md);
  letter-spacing: 0.08em;
}

.explain p {
  margin: 0;
  font-size: var(--text-md);
  line-height: 1.85;
  color: var(--ink-2);
}

@media (max-width: 840px) {
  .quote-band {
    grid-template-columns: 1fr;
    gap: var(--space-5);
  }
  .facts {
    grid-template-columns: 1fr 1fr;
  }
  .ranges {
    width: 100%;
    margin-left: 0;
    margin-top: var(--space-2);
    flex-wrap: wrap;
  }
  .section-head {
    flex-wrap: wrap;
  }
  .chart-stats {
    gap: var(--space-5);
  }
  .cn-summary {
    gap: var(--space-3) var(--space-5);
  }
  .cn-grid {
    grid-template-columns: 1fr 1fr;
  }
  .bank-cards {
    grid-template-columns: 1fr;
  }
  .bc-buy {
    font-size: var(--text-2xl);
  }
  .bc-sell {
    font-size: var(--text-xl);
  }
}

@media (max-width: 560px) {
  .cn-grid {
    grid-template-columns: 1fr;
  }
  .brand {
    flex-direction: row;
    align-items: baseline;
    gap: var(--space-2);
    flex-wrap: wrap;
  }
  .brand-name {
    min-width: 68px;
  }
  .brand-price {
    font-size: var(--text-xl);
  }
  .brand-delta {
    margin-left: auto;
  }
}
</style>
