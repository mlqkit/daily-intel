<script setup>
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import { ElBacktop } from 'element-plus'
import 'element-plus/es/components/backtop/style/css'
import SiteHeader from './components/SiteHeader.vue'
import SiteFooter from './components/SiteFooter.vue'
import MarketTicker from './components/MarketTicker.vue'

const route = useRoute()
const isAdmin = computed(() => Boolean(route.meta?.admin))
</script>

<template>
  <template v-if="isAdmin">
    <RouterView />
  </template>

  <template v-else>
    <SiteHeader />
    <MarketTicker />
    <main>
      <RouterView />
    </main>
    <SiteFooter />

    <ElBacktop :right="24" :bottom="32" :visibility-height="600">
      <span class="backtop">回到顶部</span>
    </ElBacktop>
  </template>
</template>

<style>
main {
  min-height: 60vh;
}

.backtop {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  background: rgba(15, 20, 26, 0.86);
  color: var(--on-ink-strong);
  font-size: var(--text-xs);
  line-height: 1.3;
  text-align: center;
  border-radius: var(--radius-sm);
  letter-spacing: 0.02em;
}
</style>
