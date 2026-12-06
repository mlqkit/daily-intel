<script setup>
const year = new Date().getFullYear()
const sources = [
  '快讯：新浪财经 7×24',
  '行情：新浪财经',
  '油价：汽油价格网',
  '优惠：值得海淘',
]
</script>

<template>
  <footer class="foot">
    <div class="shell foot-inner">
      <div class="left">
        <span class="mark">情报台</span>
        <p>公开信息聚合，仅供个人参考。价格与行情以官方发布为准。</p>
      </div>
      <ul class="sources">
        <li v-for="s in sources" :key="s">{{ s }}</li>
      </ul>
    </div>
    <div class="shell copy">
      <span>© {{ year }} 情报台</span>
      <RouterLink to="/admin" class="admin-link">管理端</RouterLink>
    </div>
  </footer>
</template>

<style scoped>
.foot {
  margin-top: 56px;
  background: var(--ink);
  color: var(--on-ink-muted);
  padding: 34px 0 22px;
  font-size: 12.5px;
}

.foot-inner {
  display: flex;
  gap: 32px;
  justify-content: space-between;
  align-items: flex-start;
}

.left {
  max-width: 380px;
}

.mark {
  font-family: var(--font-display);
  color: var(--paper-2);
  font-size: 17px;
  letter-spacing: 0.2em;
  display: inline-block;
  margin-bottom: 8px;
}

.left p {
  margin: 0;
  line-height: 1.7;
}

.sources {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 5px;
  text-align: right;
}

.copy {
  margin-top: 22px;
  padding-top: 14px;
  border-top: 1px solid var(--on-ink-line);
  color: var(--on-ink-muted);
  font-size: 11.5px;
  letter-spacing: 0.06em;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.admin-link {
  color: var(--on-ink-muted);
  border-bottom: 1px solid var(--on-ink-line);
  transition: color 0.15s;
}

.admin-link:hover {
  color: var(--on-ink-strong);
}

@media (max-width: 640px) {
  .foot-inner {
    flex-direction: column;
    gap: 18px;
  }
  .sources {
    text-align: left;
  }
}
</style>
