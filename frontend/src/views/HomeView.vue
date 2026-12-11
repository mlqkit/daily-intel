<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import { clockTime, dayLabel, money, timeAgo } from '../utils/format'
import { reportDealClick } from '../utils/track'
import PriceDelta from '../components/PriceDelta.vue'
import StateBlock from '../components/StateBlock.vue'

const flash = ref({ loading: true, error: '', items: [] })
const deals = ref({ loading: true, error: '', items: [] })
const quotes = ref({ loading: true, error: '', items: [] })
const fuel = ref({ loading: true, error: '', data: null })
const goldCn = ref(null)

const goldQuote = computed(() => quotes.value.items.find((q) => q.symbol === 'hf_XAU'))
const goldCny = computed(() => quotes.value.items.find((q) => q.symbol === 'nf_AU0'))
const oilQuote = computed(() => quotes.value.items.find((q) => q.symbol === 'hf_OIL'))
const usdOil = computed(() => quotes.value.items.find((q) => q.symbol === 'hf_CL'))

async function loadFlash() {
  flash.value = { ...flash.value, loading: true, error: '' }
  try {
    const res = await api.flashes({ size: 14 })
    flash.value = { loading: false, error: '', items: res.items }
  } catch (e) {
    flash.value = { loading: false, error: e.message, items: [] }
  }
}

async function loadDeals() {
  deals.value = { ...deals.value, loading: true, error: '' }
  try {
    const res = await api.deals({ size: 6 })
    deals.value = { loading: false, error: '', items: res.items }
  } catch (e) {
    deals.value = { loading: false, error: e.message, items: [] }
  }
}

async function loadQuotes() {
  quotes.value = { ...quotes.value, loading: true, error: '' }
  try {
    quotes.value = { loading: false, error: '', items: await api.quotes() }
  } catch (e) {
    quotes.value = { loading: false, error: e.message, items: [] }
  }
}

async function loadFuel() {
  fuel.value = { ...fuel.value, loading: true, error: '' }
  try {
    fuel.value = { loading: false, error: '', data: await api.fuelLocal() }
  } catch (e) {
    fuel.value = { loading: false, error: e.message, data: null }
  }
}

async function loadGoldCn() {
  try {
    goldCn.value = await api.goldCn()
  } catch {
    goldCn.value = null
  }
}

onMounted(() => {
  loadFlash()
  loadDeals()
  loadQuotes()
  loadFuel()
  loadGoldCn()
})
</script>

<template>
  <div class="shell home">
    <!-- 头条：今日黄金 -->
    <section class="lead" aria-labelledby="lead-title">
      <div class="lead-meta">
        <span class="kicker">今日黄金</span>
        <span class="asof">伦敦金 · 美元/盎司</span>
      </div>

      <div class="lead-body">
        <div class="lead-main">
          <div v-if="goldQuote" class="big">
            <span class="num big-num">{{ money(goldQuote.price) }}</span>
            <PriceDelta
              :value="goldQuote.change"
              :pct="goldQuote.change_pct"
              size="lg"
            />
          </div>
          <p v-else class="big-num placeholder">—</p>

          <p class="lead-note">
            伦敦金现报
            <b v-if="goldQuote">{{ money(goldQuote.price) }}</b> 美元/盎司，日内振幅
            <b v-if="goldQuote">{{ money(goldQuote.high - goldQuote.low) }}</b> 美元。国内沪金主力
            <b v-if="goldCny">{{ money(goldCny.price) }}</b> 元/克<template v-if="goldCn?.jewelry_avg"
              >，品牌首饰金均价 <b>{{ money(goldCn.jewelry_avg) }}</b> 元/克</template
            >。
          </p>

          <div class="lead-actions">
            <RouterLink to="/gold" class="btn-primary">看黄金走势</RouterLink>
            <RouterLink to="/fuel" class="btn-ghost">查本地油价</RouterLink>
          </div>
        </div>

        <aside class="lead-side" aria-label="原油行情">
          <div class="oil-row">
            <span class="oil-name">布伦特原油</span>
            <span class="num oil-price">{{ oilQuote ? money(oilQuote.price) : '—' }}</span>
            <PriceDelta
              v-if="oilQuote"
              :value="oilQuote.change"
              :pct="oilQuote.change_pct"
              size="sm"
            />
          </div>
          <div class="oil-row">
            <span class="oil-name">纽约原油</span>
            <span class="num oil-price">{{ usdOil ? money(usdOil.price) : '—' }}</span>
            <PriceDelta
              v-if="usdOil"
              :value="usdOil.change"
              :pct="usdOil.change_pct"
              size="sm"
            />
          </div>
          <div class="oil-note">单位：美元/桶 · 数据来自新浪财经</div>
        </aside>
      </div>
    </section>

    <!-- 三栏版面 -->
    <div class="board">
      <!-- 快讯 -->
      <section class="col flash-col" aria-labelledby="flash-title">
        <div class="section-head">
          <h2 id="flash-title">情报快讯</h2>
          <span class="sub">7×24 实时</span>
          <RouterLink to="/flash" class="more">全部</RouterLink>
        </div>

        <StateBlock
          :loading="flash.loading"
          :error="flash.error"
          :empty="!flash.items.length"
          empty-text="快讯正在采集"
          :rows="6"
          @retry="loadFlash"
        >
          <ol class="feed">
            <li v-for="item in flash.items" :key="item.id" class="feed-item">
              <div class="stamp">
                <span class="num t">{{ clockTime(item.published_at) }}</span>
                <span class="d">{{ dayLabel(item.published_at) }}</span>
              </div>
              <div class="body">
                <a
                  v-if="item.url"
                  :href="item.url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="text"
                  >{{ item.content }}</a
                >
                <span v-else class="text">{{ item.content }}</span>
                <span v-if="item.tags" class="tags">{{ item.tags.replace(/,/g, ' / ') }}</span>
              </div>
            </li>
          </ol>
        </StateBlock>
      </section>

      <!-- 羊毛 -->
      <section class="col deal-col" aria-labelledby="deal-title">
        <div class="section-head">
          <h2 id="deal-title">羊毛福利</h2>
          <span class="sub">实时好价</span>
          <RouterLink to="/deals" class="more">全部</RouterLink>
        </div>

        <StateBlock
          :loading="deals.loading"
          :error="deals.error"
          :empty="!deals.items.length"
          empty-text="优惠正在采集"
          :rows="6"
          @retry="loadDeals"
        >
          <ul class="deal-list">
            <li v-for="item in deals.items" :key="item.id" class="deal">
              <a :href="item.url" target="_blank" rel="noopener noreferrer" class="deal-link" @click="reportDealClick(item.id)">
                <span class="deal-thumb">
                  <img
                    v-if="item.image"
                    :src="item.image"
                    :alt="item.title"
                    loading="lazy"
                    referrerpolicy="no-referrer"
                  />
                  <span v-else class="thumb-fallback">惠</span>
                </span>
                <span class="deal-body">
                  <span class="deal-title">{{ item.title }}</span>
                  <span class="deal-meta">
                    <span v-if="item.price !== null" class="num deal-price">¥{{ money(item.price) }}</span>
                    <span class="deal-mall">{{ item.mall }}</span>
                    <span class="deal-time">{{ timeAgo(item.published_at) }}</span>
                  </span>
                </span>
              </a>
            </li>
          </ul>
        </StateBlock>
      </section>

      <!-- 油价 -->
      <section class="col fuel-col" aria-labelledby="fuel-title">
        <div class="section-head">
          <h2 id="fuel-title">今日油价</h2>
          <span class="sub">{{ fuel.data?.province || '本地' }}</span>
          <RouterLink to="/fuel" class="more">全国</RouterLink>
        </div>

        <StateBlock
          :loading="fuel.loading"
          :error="fuel.error"
          :empty="!fuel.data?.prices"
          empty-text="油价正在采集"
          :rows="4"
          @retry="loadFuel"
        >
          <div v-if="fuel.data" class="fuel-card">
            <p class="loc">
              <span class="pin" aria-hidden="true"></span>
              {{ fuel.data.province }}
              <span v-if="fuel.data.city" class="city">· {{ fuel.data.city }}</span>
              <span class="auto">{{ fuel.data.detected ? '按 IP 定位' : '默认地区' }}</span>
            </p>

            <div class="fuel-grid">
              <div class="fuel-cell">
                <span class="grade">92#</span>
                <span class="num fuel-price">{{ money(fuel.data.prices.p92) }}</span>
              </div>
              <div class="fuel-cell">
                <span class="grade">95#</span>
                <span class="num fuel-price">{{ money(fuel.data.prices.p95) }}</span>
              </div>
              <div class="fuel-cell">
                <span class="grade">98#</span>
                <span class="num fuel-price">{{ money(fuel.data.prices.p98) }}</span>
              </div>
              <div class="fuel-cell">
                <span class="grade">0#柴油</span>
                <span class="num fuel-price">{{ money(fuel.data.prices.p0) }}</span>
              </div>
            </div>

            <p v-if="fuel.data.prices.adjust_note" class="adjust">
              {{ fuel.data.prices.adjust_note }}
            </p>

            <div class="avg">
              <span class="avg-label">全国均价</span>
              <span class="num">92# {{ money(fuel.data.national_avg.p92) }}</span>
              <span class="num">95# {{ money(fuel.data.national_avg.p95) }}</span>
              <span class="num">0# {{ money(fuel.data.national_avg.p0) }}</span>
            </div>
          </div>
        </StateBlock>
      </section>
    </div>
  </div>
</template>

<style scoped>
.home {
  padding-top: var(--space-6);
}

/* ---------- 头条 ---------- */
.lead {
  border-top: 3px solid var(--ink);
  padding-top: var(--space-4);
  margin-bottom: var(--gap);
}

.lead-meta {
  display: flex;
  align-items: baseline;
  gap: var(--space-3);
  margin-bottom: var(--space-3);
}

.kicker {
  font-family: var(--font-display);
  font-size: var(--text-sm);
  letter-spacing: 0.32em;
  color: var(--gold);
}

.asof {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.06em;
}

.lead-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: var(--gap);
  align-items: start;
}

.big {
  display: flex;
  align-items: baseline;
  gap: var(--space-4);
  flex-wrap: wrap;
}

.big-num {
  font-family: var(--font-display);
  font-size: clamp(46px, 8vw, 82px);
  font-weight: 700;
  line-height: 1;
  letter-spacing: -0.02em;
  color: var(--ink);
}

.placeholder {
  color: var(--line);
}

.lead-note {
  margin: var(--space-3) 0 0;
  max-width: 46ch;
  font-size: var(--text-md);
  color: var(--ink-2);
  line-height: 1.85;
}

.lead-note b {
  font-family: var(--font-num);
  font-weight: 600;
}

.lead-actions {
  display: flex;
  gap: var(--space-3);
  margin-top: var(--space-5);
  flex-wrap: wrap;
}

.btn-primary,
.btn-ghost {
  display: inline-block;
  padding: var(--space-2) var(--space-5);
  font-size: var(--text-sm);
  letter-spacing: 0.04em;
  border-radius: var(--radius);
  transition: background 0.16s, color 0.16s, border-color 0.16s;
}

.btn-primary {
  background: var(--ink);
  color: var(--paper-2);
}

.btn-primary:hover {
  background: var(--ink-2);
}

.btn-ghost {
  border: 1px solid var(--line);
  color: var(--ink-2);
}

.btn-ghost:hover {
  border-color: var(--ink);
}

.lead-side {
  border-left: 1px solid var(--line);
  padding-left: var(--space-6);
}

.oil-row {
  display: grid;
  grid-template-columns: 1fr auto;
  grid-template-areas:
    'name price'
    'delta delta';
  align-items: baseline;
  padding: var(--space-3) 0;
  border-bottom: 1px solid var(--line-soft);
}

.oil-row:first-child {
  padding-top: 0;
}

.oil-name {
  grid-area: name;
  font-size: var(--text-sm);
  color: var(--ink-2);
}

.oil-price {
  grid-area: price;
  font-size: var(--text-xl);
  font-weight: 600;
}

.oil-row :deep(.delta) {
  grid-area: delta;
  margin-top: var(--space-1);
}

.oil-note {
  margin-top: var(--space-3);
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.03em;
}

/* ---------- 三栏 ---------- */
.board {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr) minmax(0, 0.85fr);
  gap: var(--gap);
}

.col {
  min-width: 0;
}

.flash-col {
  border-top: 2px solid var(--flash);
}

.deal-col {
  border-top: 2px solid var(--deal);
}

.fuel-col {
  border-top: 2px solid var(--oil);
}

.col .section-head {
  border-bottom-width: 1px;
}

/* 快讯时间线 */
.feed {
  list-style: none;
  margin: 0;
  padding: 0;
}

.feed-item {
  display: grid;
  grid-template-columns: 62px minmax(0, 1fr);
  gap: var(--space-3);
  padding: var(--space-3) 0;
  border-bottom: 1px dotted var(--line);
}

.feed-item:last-child {
  border-bottom: 0;
}

.stamp {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}

.stamp .t {
  font-size: var(--text-base);
  font-weight: 600;
  color: var(--flash);
}

.stamp .d {
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.body {
  min-width: 0;
}

.text {
  display: block;
  font-size: var(--text-base);
  line-height: 1.72;
  color: var(--ink-2);
}

a.text:hover {
  color: var(--ink);
  text-decoration: underline;
  text-decoration-color: var(--line);
  text-underline-offset: 3px;
}

.tags {
  display: inline-block;
  margin-top: var(--space-1);
  font-size: var(--text-xs);
  color: var(--flash);
  letter-spacing: 0.04em;
  opacity: 0.72;
}

/* 羊毛 */
.deal-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.deal {
  border-bottom: 1px dotted var(--line);
}

.deal:last-child {
  border-bottom: 0;
}

.deal-link {
  display: grid;
  grid-template-columns: 76px minmax(0, 1fr);
  gap: var(--space-3);
  padding: var(--space-3) 0;
  align-items: center;
}

.deal-thumb {
  width: 76px;
  height: 76px;
  background: var(--paper-2);
  border: 1px solid var(--line-soft);
  display: grid;
  place-items: center;
  overflow: hidden;
}

.deal-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.thumb-fallback {
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  color: var(--line);
}

.deal-body {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.deal-title {
  font-size: var(--text-base);
  line-height: 1.5;
  color: var(--ink-2);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.deal-link:hover .deal-title {
  color: var(--ink);
}

.deal-meta {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  font-size: var(--text-xs);
  color: var(--ink-4);
}

.deal-price {
  color: var(--deal);
  font-size: var(--text-base);
  font-weight: 600;
}

.deal-mall {
  padding: 1px var(--space-1);
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  color: var(--ink-3);
}

.deal-time {
  margin-left: auto;
}

/* 油价 */
.loc {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin: 0 0 var(--space-3);
  font-size: var(--text-base);
  font-weight: 600;
}

.pin {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--oil);
  flex: none;
}

.city {
  font-weight: 400;
  color: var(--ink-3);
}

.auto {
  margin-left: auto;
  font-size: var(--text-xs);
  font-weight: 400;
  color: var(--ink-4);
  letter-spacing: 0.03em;
}

.fuel-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1px;
  background: var(--line);
  border: 1px solid var(--line);
}

.fuel-cell {
  background: var(--paper-2);
  padding: var(--space-3) var(--space-3);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.grade {
  font-size: var(--text-xs);
  color: var(--ink-4);
  letter-spacing: 0.04em;
}

.fuel-price {
  font-size: var(--text-2xl);
  font-weight: 600;
  color: var(--ink);
  line-height: 1.2;
}

.adjust {
  margin: var(--space-3) 0 0;
  padding: var(--space-2) var(--space-3);
  background: var(--tint-info);
  border-left: 2px solid var(--oil);
  font-size: var(--text-sm);
  line-height: 1.6;
  color: var(--ink-2);
}

.avg {
  margin-top: var(--space-3);
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-3);
  font-size: var(--text-xs);
  color: var(--ink-3);
}

.avg-label {
  color: var(--ink-4);
}

/* ---------- 响应式 ---------- */
@media (max-width: 1100px) {
  .board {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }
  .fuel-col {
    grid-column: 1 / -1;
  }
  .fuel-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

@media (max-width: 840px) {
  .lead-body {
    grid-template-columns: 1fr;
    gap: var(--space-5);
  }
  .lead-side {
    border-left: 0;
    border-top: 1px solid var(--line);
    padding-left: 0;
    padding-top: var(--space-4);
    display: grid;
    grid-template-columns: 1fr 1fr;
    column-gap: var(--space-5);
  }
  .oil-note {
    grid-column: 1 / -1;
  }
  .board {
    grid-template-columns: 1fr;
  }
  .fuel-col {
    grid-column: auto;
  }
}

@media (max-width: 560px) {
  .fuel-grid {
    grid-template-columns: 1fr 1fr;
  }
  .big-num {
    font-size: 52px;
  }
  .feed-item {
    grid-template-columns: 54px minmax(0, 1fr);
    gap: var(--space-2);
  }
  .deal-link {
    grid-template-columns: 64px minmax(0, 1fr);
  }
  .deal-thumb {
    width: 64px;
    height: 64px;
  }
}
</style>
