<template>
  <div v-if="data" class="px-4 py-2 bg-gray-800 border-t border-gray-700">
    <div class="flex gap-4 text-sm overflow-x-auto">
      <div v-if="data.valuation" class="flex gap-4">
        <div class="text-center">
          <div class="text-gray-400 text-xs">PE(TTM)</div>
          <div class="font-medium" :class="peColor">{{ formatNum(data.valuation.pe_ttm) }}</div>
        </div>
        <div class="text-center">
          <div class="text-gray-400 text-xs">PB</div>
          <div class="font-medium">{{ formatNum(data.valuation.pb) }}</div>
        </div>
        <div class="text-center">
          <div class="text-gray-400 text-xs">总市值</div>
          <div class="font-medium">{{ formatMarketCap(data.valuation.total_market_cap) }}</div>
        </div>
      </div>
      <div v-if="data.industry && data.industry.industry" class="text-center">
        <div class="text-gray-400 text-xs">行业</div>
        <div class="font-medium text-blue-400">{{ data.industry.industry }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  data: Object,
})

const peColor = computed(() => {
  if (!props.data?.valuation?.pe_ttm) return 'text-white'
  const pe = props.data.valuation.pe_ttm
  if (pe < 20) return 'text-green-400'
  if (pe > 50) return 'text-red-400'
  return 'text-yellow-400'
})

function formatNum(val) {
  if (val === null || val === undefined) return '-'
  return Number(val).toFixed(2)
}

function formatMarketCap(val) {
  if (!val) return '-'
  if (val >= 1e12) return (val / 1e12).toFixed(2) + '万亿'
  if (val >= 1e8) return (val / 1e8).toFixed(0) + '亿'
  return val.toLocaleString()
}
</script>
