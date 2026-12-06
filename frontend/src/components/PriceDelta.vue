<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: { type: Number, default: 0 },
  pct: { type: Number, default: null },
  size: { type: String, default: 'md' },
})

const tone = computed(() => (props.value > 0 ? 'up' : props.value < 0 ? 'down' : 'flat'))
const arrow = computed(() => (props.value > 0 ? '▲' : props.value < 0 ? '▼' : '—'))
const abs = computed(() =>
  Math.abs(props.value).toLocaleString('zh-CN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }),
)
const absPct = computed(() =>
  props.pct === null ? '' : `${Math.abs(props.pct).toFixed(2)}%`,
)
</script>

<template>
  <span class="delta num" :class="[tone, size]">
    <span class="arrow">{{ arrow }}</span>
    <span>{{ abs }}</span>
    <span v-if="absPct" class="pct">({{ absPct }})</span>
  </span>
</template>

<style scoped>
.delta {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  font-size: 13px;
}

.delta.up {
  color: var(--up);
}

.delta.down {
  color: var(--down);
}

.delta.flat {
  color: var(--ink-4);
}

.arrow {
  font-size: 0.72em;
}

.delta.sm {
  font-size: 11.5px;
}

.delta.lg {
  font-size: 16px;
}

.pct {
  opacity: 0.82;
}
</style>
