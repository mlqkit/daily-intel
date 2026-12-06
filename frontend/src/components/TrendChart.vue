<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import { LineChart } from 'echarts/charts'
import {
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
  MarkLineComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([
  LineChart,
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
  MarkLineComponent,
  CanvasRenderer,
])

const props = defineProps({
  points: { type: Array, default: () => [] },
  color: { type: String, default: '#856220' },
  unit: { type: String, default: '' },
  height: { type: String, default: '320px' },
})

// 从 CSS 令牌取色，保证图表与页面共用一套调色板
function token(name, fallback) {
  if (typeof window === 'undefined') return fallback
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return v || fallback
}

const el = ref(null)
let chart = null
let ro = null

const dates = computed(() => props.points.map((p) => p.date.slice(5)))
const closes = computed(() => props.points.map((p) => p.close))

function render() {
  if (!chart) return
  const values = closes.value
  const min = values.length ? Math.min(...values) : 0
  const max = values.length ? Math.max(...values) : 0
  const pad = (max - min) * 0.12 || 1

  chart.setOption(
    {
      animationDuration: 500,
      grid: { left: 8, right: 14, top: 18, bottom: 40, containLabel: true },
      tooltip: {
        trigger: 'axis',
        backgroundColor: token('--chart-tip-bg', '#12161b'),
        borderWidth: 0,
        padding: [8, 12],
        textStyle: { color: token('--chart-tip-fg', '#f2f2ee'), fontSize: 12 },
        axisPointer: {
          type: 'line',
          lineStyle: { color: token('--ink-4', '#666f76'), width: 1 },
        },
        formatter: (params) => {
          const p = params[0]
          const v = Number(p.value)
          return `${p.axisValue}<br/><b>${v.toLocaleString('zh-CN', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
          })}</b> ${props.unit}`
        },
      },
      xAxis: {
        type: 'category',
        data: dates.value,
        boundaryGap: false,
        axisLine: { lineStyle: { color: token('--chart-axis', '#d8dbd2') } },
        axisTick: { show: false },
        axisLabel: {
          color: token('--ink-4', '#666f76'),
          fontSize: 10.5,
          interval: 'auto',
        },
      },
      yAxis: {
        type: 'value',
        min: +(min - pad).toFixed(2),
        max: +(max + pad).toFixed(2),
        splitLine: { lineStyle: { color: token('--chart-grid', '#e6e8e1'), type: [3, 3] } },
        axisLabel: { color: token('--ink-4', '#666f76'), fontSize: 10.5 },
      },
      dataZoom: [
        { type: 'inside', throttle: 60 },
        {
          type: 'slider',
          height: 16,
          bottom: 6,
          borderColor: 'transparent',
          backgroundColor: token('--chart-zoom-bg', '#e9ebe4'),
          fillerColor: 'rgba(18,22,27,0.10)',
          handleStyle: { color: token('--ink', '#12161b') },
          moveHandleStyle: { color: token('--ink', '#12161b') },
          textStyle: { color: token('--ink-4', '#666f76'), fontSize: 10 },
        },
      ],
      series: [
        {
          type: 'line',
          data: values,
          showSymbol: false,
          smooth: 0.15,
          lineStyle: { width: 1.8, color: props.color },
          itemStyle: { color: props.color },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: hexA(props.color, 0.22) },
              { offset: 1, color: hexA(props.color, 0.01) },
            ]),
          },
          markLine: {
            silent: true,
            symbol: 'none',
            label: { show: false },
            lineStyle: {
              color: token('--ink-4', '#666f76'),
              type: [4, 4],
              width: 1,
              opacity: 0.5,
            },
            data: values.length ? [{ yAxis: values[values.length - 1] }] : [],
          },
        },
      ],
    },
    true,
  )
}

function hexA(hex, alpha) {
  const h = hex.replace('#', '')
  const r = parseInt(h.slice(0, 2), 16)
  const g = parseInt(h.slice(2, 4), 16)
  const b = parseInt(h.slice(4, 6), 16)
  return `rgba(${r},${g},${b},${alpha})`
}

onMounted(() => {
  chart = echarts.init(el.value, null, { renderer: 'canvas' })
  render()
  ro = new ResizeObserver(() => chart && chart.resize())
  ro.observe(el.value)
})

onBeforeUnmount(() => {
  ro?.disconnect()
  chart?.dispose()
  chart = null
})

watch(() => props.points, render, { deep: true })
</script>

<template>
  <div ref="el" class="chart" :style="{ height }" role="img" aria-label="价格走势图" />
</template>

<style scoped>
.chart {
  width: 100%;
}
</style>
