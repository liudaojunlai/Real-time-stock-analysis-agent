<template>
  <div class="flex-1 p-2 min-h-0">
    <div ref="chartRef" class="w-full h-full min-h-[300px]"></div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  chartData: Object,
  indicators: Array,
})

const chartRef = ref(null)
let chart = null

onMounted(() => {
  chart = echarts.init(chartRef.value, 'dark')
  window.addEventListener('resize', () => chart?.resize())
})

onUnmounted(() => {
  chart?.dispose()
  window.removeEventListener('resize', () => chart?.resize())
})

watch(() => props.chartData, (data) => {
  if (data && data.price_data) {
    renderChart(data)
  }
}, { deep: true })

watch(() => props.indicators, () => {
  if (props.chartData?.price_data) {
    renderChart(props.chartData)
  }
}, { deep: true })

function renderChart(data) {
  if (!chart || !data.price_data) return

  const klineData = data.price_data
  const dates = klineData.map(d => d.date)
  const ohlc = klineData.map(d => [d.open, d.close, d.low, d.high])
  const volumes = klineData.map(d => d.volume)

  const grids = [
    { left: '8%', right: '3%', top: '5%', height: '55%' },
    { left: '8%', right: '3%', top: '65%', height: '15%' },
  ]

  const xAxes = [
    { type: 'category', data: dates, gridIndex: 0, axisLabel: { show: false } },
    { type: 'category', data: dates, gridIndex: 1 },
  ]

  const yAxes = [
    { scale: true, gridIndex: 0, splitLine: { lineStyle: { color: '#333' } } },
    { scale: true, gridIndex: 1, splitLine: { lineStyle: { color: '#333' } } },
  ]

  const series = [
    {
      name: data.name || '股票',
      type: 'candlestick',
      data: ohlc,
      xAxisIndex: 0,
      yAxisIndex: 0,
      itemStyle: {
        color: '#ef4444',
        color0: '#22c55e',
        borderColor: '#ef4444',
        borderColor0: '#22c55e',
      },
    },
    {
      name: '成交量',
      type: 'bar',
      data: volumes,
      xAxisIndex: 1,
      yAxisIndex: 1,
      itemStyle: {
        color: (params) => {
          const d = klineData[params.dataIndex]
          return d.close >= d.open ? '#ef4444' : '#22c55e'
        },
      },
    },
  ]

  // MA lines
  if (props.indicators?.includes('ma') || props.indicators?.includes('bollinger')) {
    const maPeriods = [5, 10, 20, 60]
    const maColors = ['#f59e0b', '#3b82f6', '#a855f7', '#ec4899']
    maPeriods.forEach((period, idx) => {
      if (klineData.length >= period) {
        const maData = calculateMA(klineData, period)
        series.push({
          name: `MA${period}`,
          type: 'line',
          data: maData,
          xAxisIndex: 0,
          yAxisIndex: 0,
          smooth: true,
          lineStyle: { width: 1, color: maColors[idx] },
          symbol: 'none',
        })
      }
    })
  }

  const option = {
    backgroundColor: '#1f2937',
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
    },
    legend: {
      data: series.map(s => s.name),
      top: 0,
      textStyle: { color: '#9ca3af', fontSize: 11 },
    },
    grid: grids,
    xAxis: xAxes,
    yAxis: yAxes,
    series,
    dataZoom: [
      { type: 'inside', xAxisIndex: [0, 1], start: 60, end: 100 },
      { type: 'slider', xAxisIndex: [0, 1], start: 60, end: 100, top: '85%', height: 20 },
    ],
  }

  chart.setOption(option, true)
}

function calculateMA(data, period) {
  const result = []
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      result.push(null)
    } else {
      let sum = 0
      for (let j = 0; j < period; j++) {
        sum += data[i - j].close
      }
      result.push(+(sum / period).toFixed(2))
    }
  }
  return result
}
</script>
