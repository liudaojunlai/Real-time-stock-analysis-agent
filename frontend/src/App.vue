<template>
  <div class="h-screen flex flex-col bg-gray-900 text-white">
    <!-- Header -->
    <header class="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
      <div class="flex items-center gap-4">
        <h1 class="text-lg font-bold text-blue-400">Stock Agent</h1>
        <StockSelector @select="onStockSelect" />
      </div>
      <div class="flex items-center gap-3 text-sm">
        <!-- 实时价格显示 -->
        <div v-if="currentQuote" class="flex items-center gap-2">
          <span class="text-white font-medium">{{ currentQuote.name }}</span>
          <span class="font-bold" :class="currentQuote.change >= 0 ? 'text-red-400' : 'text-green-400'">
            {{ currentQuote.price }}
          </span>
          <span :class="currentQuote.change_pct >= 0 ? 'text-red-400' : 'text-green-400'" class="text-xs">
            {{ currentQuote.change_pct >= 0 ? '+' : '' }}{{ currentQuote.change_pct }}%
          </span>
          <span class="text-gray-500 text-xs animate-pulse">LIVE</span>
        </div>
        <span class="text-gray-400">{{ currentTime }}</span>
        <span :class="wsConnected ? 'text-green-400' : 'text-red-400'">
          {{ wsConnected ? '已连接' : '未连接' }}
        </span>
      </div>
    </header>

    <!-- Main Content -->
    <div class="flex-1 flex overflow-hidden">
      <!-- Left: Chart + Indicators -->
      <div class="flex-1 flex flex-col overflow-hidden">
        <StockChart :chartData="chartData" :indicators="activeIndicators" />
        <!-- Indicator Toggles -->
        <div class="px-4 py-2 bg-gray-800 border-t border-gray-700 flex gap-2 flex-wrap">
          <button
            v-for="ind in allIndicators"
            :key="ind.key"
            :class="['indicator-btn', activeIndicators.includes(ind.key) ? 'active' : '']"
            @click="toggleIndicator(ind.key)"
          >
            {{ ind.label }}
          </button>
        </div>
        <!-- Fundamental Cards -->
        <FundamentalCard v-if="fundamentalData" :data="fundamentalData" />
      </div>

      <!-- Right: Chat Panel -->
      <div class="w-[400px] border-l border-gray-700 flex flex-col">
        <ChatPanel
          :messages="chatHistory"
          :isLoading="isLoading"
          @send="onSendMessage"
          @clear="onClearChat"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import StockSelector from './components/StockSelector.vue'
import StockChart from './components/StockChart.vue'
import ChatPanel from './components/ChatPanel.vue'
import FundamentalCard from './components/FundamentalCard.vue'
import { useChat } from './composables/useChat.js'
import { useWebSocket } from './composables/useWebSocket.js'
import { getHistory } from './services/api.js'

const { chatHistory, isLoading, currentChartData, sendMessage, clearHistory } = useChat()
const { connected: wsConnected, latestQuotes, watchSymbol } = useWebSocket()

const chartData = ref(null)
const fundamentalData = ref(null)
const currentTime = ref('')
const currentSymbol = ref(null)
const activeIndicators = ref(['ma'])
const allIndicators = [
  { key: 'ma', label: '均线' },
  { key: 'macd', label: 'MACD' },
  { key: 'kdj', label: 'KDJ' },
  { key: 'rsi', label: 'RSI' },
  { key: 'bollinger', label: '布林带' },
  { key: 'volume', label: '成交量' },
]

let timer = null

// 实时价格 computed
const currentQuote = computed(() => {
  if (!currentSymbol.value) return null
  return latestQuotes.value[currentSymbol.value] || null
})

onMounted(() => {
  updateTime()
  timer = setInterval(updateTime, 1000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})

function updateTime() {
  currentTime.value = new Date().toLocaleTimeString('zh-CN')
}

function toggleIndicator(key) {
  const idx = activeIndicators.value.indexOf(key)
  if (idx >= 0) {
    activeIndicators.value.splice(idx, 1)
  } else {
    activeIndicators.value.push(key)
  }
}

async function onStockSelect(stock) {
  currentSymbol.value = stock.symbol
  // 订阅实时行情
  watchSymbol(stock.symbol)
  try {
    const historyData = await getHistory(stock.symbol)
    chartData.value = { price_data: historyData.data, symbol: stock.symbol, name: stock.name }
  } catch (e) {
    console.error('获取历史数据失败:', e)
  }
}

async function onSendMessage(message) {
  const result = await sendMessage(message)
  if (result && result.chart_data) {
    if (result.chart_data.price_data) {
      chartData.value = result.chart_data
      // 订阅该股票实时行情
      if (result.chart_data.symbol) {
        currentSymbol.value = result.chart_data.symbol
        watchSymbol(result.chart_data.symbol)
      }
    }
    if (result.chart_data.fundamental) {
      fundamentalData.value = result.chart_data.fundamental
    }
    if (result.chart_data.indicators) {
      chartData.value = { ...chartData.value, indicators: result.chart_data.indicators }
    }
  }
}

function onClearChat() {
  clearHistory()
}
</script>
