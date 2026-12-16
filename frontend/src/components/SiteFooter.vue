<script setup>
const year = new Date().getFullYear()
const sources = [
  '快讯：新浪财经 7×24',
  '行情：新浪财经',
  '油价：今日油价网',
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
    </div>
  </footer>
</template>

<style scoped>
.foot {
  position: relative;
  margin-top: var(--space-8);
  background: var(--paper-2);
  border-top: 1px solid var(--line);
  color: var(--ink-3);
  padding: var(--space-6) 0 var(--space-5);
  font-size: var(--text-sm);
}

.foot::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: var(--ribbon);
}

.foot-inner {
  display: flex;
  gap: var(--space-6);
  justify-content: space-between;
  align-items: flex-start;
}

.left {
  max-width: 380px;
}

.mark {
  font-family: var(--font-display);
  color: var(--ink);
  font-size: var(--text-lg);
  letter-spacing: 0.2em;
  display: inline-block;
  margin-bottom: var(--space-2);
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
  gap: var(--space-1);
  text-align: right;
}

.copy {
  margin-top: var(--space-5);
  padding-top: var(--space-3);
  border-top: 1px solid var(--line);
  color: var(--ink-4);
  font-size: var(--text-xs);
  letter-spacing: 0.06em;
  display: flex;
  align-items: center;
  gap: var(--space-4);
}

@media (max-width: 560px) {
  .foot-inner {
    flex-direction: column;
    gap: var(--space-4);
  }
  .sources {
    text-align: left;
  }
}
</style>
