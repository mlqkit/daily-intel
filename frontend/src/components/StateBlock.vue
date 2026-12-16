<script setup>
import { computed } from 'vue'
import { readableErrorText } from '../utils/errors'

const props = defineProps({
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  empty: { type: Boolean, default: false },
  emptyText: { type: String, default: '暂无内容' },
  rows: { type: Number, default: 4 },
})
defineEmits(['retry'])

// 兜底：任何技术性错误文案都不直接展示给用户
const errorText = computed(() => readableErrorText(props.error))
</script>

<template>
  <div v-if="loading" class="skeleton" aria-busy="true" aria-live="polite">
    <div v-for="i in rows" :key="i" class="sk-line" :style="{ width: `${100 - (i % 3) * 12}%` }" />
  </div>

  <div v-else-if="error" class="state error" role="alert">
    <p class="title">数据没能取到</p>
    <p class="desc">{{ errorText }}</p>
    <button type="button" class="retry" @click="$emit('retry')">重新加载</button>
  </div>

  <div v-else-if="empty" class="state">
    <p class="title">{{ emptyText }}</p>
    <p class="desc">数据采集完成后会自动出现在这里。</p>
  </div>

  <slot v-else />
</template>

<style scoped>
.skeleton {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-2) 0;
}

.sk-line {
  height: 14px;
  border-radius: var(--radius-sm);
  background: linear-gradient(90deg, var(--line) 25%, var(--line-soft) 37%, var(--line) 63%);
  background-size: 400% 100%;
  animation: shimmer 1.4s ease infinite;
}

@keyframes shimmer {
  0% {
    background-position: 100% 0;
  }
  100% {
    background-position: 0 0;
  }
}

.state {
  padding: var(--space-6) 0;
  border-top: 1px solid var(--line-soft);
}

.state .title {
  margin: 0 0 var(--space-1);
  font-family: var(--font-display);
  font-size: var(--text-lg);
}

.state .desc {
  margin: 0;
  font-size: var(--text-sm);
  color: var(--ink-4);
}

.state.error .title {
  color: var(--up);
}

.retry {
  margin-top: var(--space-3);
  padding: var(--space-2) var(--space-4);
  border: 1px solid var(--section, var(--ink));
  background: transparent;
  color: var(--section, var(--ink));
  border-radius: var(--radius);
  cursor: pointer;
  font-size: var(--text-sm);
  transition: background 0.15s, color 0.15s;
}

.retry:hover {
  background: var(--section, var(--ink));
  color: var(--paper-2);
}
</style>
