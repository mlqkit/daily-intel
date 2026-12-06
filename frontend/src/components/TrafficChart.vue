<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([
  BarChart,
  LineChart,
  PieChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  CanvasRenderer,
])

const props = defineProps({
  type: { type: String, default: 'bar' }, // bar | line | pie
  labels: { type: Array, default: () => [] },
  series: { type: Array, default: () => [] }, // [{ name, data, color }]
  height: { type: String, default: '260px' },
  horizontal: { type: Boolean, default: false },
})

const el = ref(null)
let chart = null
let ro = null

function token(name, fallback) {
  if (typeof window === 'undefined') return fallback
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return v || fallback
}

const PALETTE = () => [
  token('--flash', '#1e3d63'),
  token('--deal', '#8c3f4c'),
  token('--gold', '#856220'),
  token('--oil', '#1f615c'),
  token('--ink-3', '#4d575f'),
  token('--ink-4', '#666f76'),
]

function build() {
  if (!chart) return

  const palette = PALETTE()
  const tooltip = {
    backgroundColor: token('--chart-tip-bg', '#12161b'),
    borderWidth: 0,
    padding: [8, 12],
    textStyle: { color: token('--chart-tip-fg', '#f2f2ee'), fontSize: 12 },
  }

  if (props.type === 'pie') {
    chart.setOption(
      {
        tooltip: { ...tooltip, trigger: 'item', formatter: '{b}<br/>{c} ({d}%)' },
        legend: {
          orient: 'vertical',
          right: 0,
          top: 'center',
          itemWidth: 9,
          itemHeight: 9,
          textStyle: { color: token('--ink-3', '#4d575f'), fontSize: 12 },
        },
        series: [
          {
            type: 'pie',
            radius: ['52%', '76%'],
            center: ['36%', '50%'],
            avoidLabelOverlap: true,
            itemStyle: {
              borderColor: token('--paper-2', '#fbfaf8'),
              borderWidth: 2,
            },
            label: { show: false },
            data: props.labels.map((label, i) => ({
              name: label,
              value: props.series[0]?.data?.[i] ?? 0,
              itemStyle: { color: palette[i % palette.length] },
            })),
          },
        ],
      },
      true,
    )
    return
  }

  const axisLabel = { color: token('--ink-4', '#666f76'), fontSize: 10.5 }
  const categoryAxis = {
    type: 'category',
    data: props.labels,
    axisTick: { show: false },
    axisLine: { lineStyle: { color: token('--chart-axis', '#d8dbd2') } },
    axisLabel,
  }
  const valueAxis = {
    type: 'value',
    splitLine: { lineStyle: { color: token('--chart-grid', '#e6e8e1'), type: [3, 3] } },
    axisLabel,
  }

  chart.setOption(
    {
      tooltip: { ...tooltip, trigger: 'axis', axisPointer: { type: 'shadow' } },
      legend:
        props.series.length > 1
          ? {
              top: 0,
              right: 0,
              itemWidth: 9,
              itemHeight: 9,
              textStyle: { color: token('--ink-3', '#4d575f'), fontSize: 11.5 },
            }
          : undefined,
      grid: {
        left: 4,
        right: 12,
        top: props.series.length > 1 ? 30 : 14,
        bottom: 4,
        containLabel: true,
      },
      xAxis: props.horizontal ? valueAxis : categoryAxis,
      yAxis: props.horizontal ? { ...categoryAxis, inverse: true } : valueAxis,
      series: props.series.map((s, i) => ({
        name: s.name,
        type: props.type,
        data: s.data,
        barMaxWidth: props.horizontal ? 16 : 22,
        barGap: '20%',
        showSymbol: false,
        smooth: 0.2,
        lineStyle: { width: 2 },
        itemStyle: {
          color: s.color || PALETTE[i % PALETTE.length],
          borderRadius: props.type === 'bar' ? 1 : 0,
        },
      })),
    },
    true,
  )
}

onMounted(() => {
  chart = echarts.init(el.value, null, { renderer: 'canvas' })
  build()
  ro = new ResizeObserver(() => chart && chart.resize())
  ro.observe(el.value)
})

onBeforeUnmount(() => {
  ro?.disconnect()
  chart?.dispose()
  chart = null
})

watch(() => [props.labels, props.series, props.type], build, { deep: true })
</script>

<template>
  <div ref="el" class="chart" :style="{ height }" role="img" aria-label="统计图表" />
</template>

<style scoped>
.chart {
  width: 100%;
}
</style>
