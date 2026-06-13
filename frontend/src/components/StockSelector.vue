<template>
  <div class="relative">
    <input
      v-model="keyword"
      @input="onSearch"
      @focus="showDropdown = true"
      placeholder="搜索股票代码或名称..."
      class="bg-gray-700 text-white px-3 py-1.5 rounded text-sm w-60 outline-none focus:ring-1 focus:ring-blue-500"
    />
    <div
      v-if="showDropdown && results.length > 0"
      class="absolute top-full left-0 mt-1 w-60 bg-gray-800 border border-gray-600 rounded shadow-lg z-50 max-h-64 overflow-y-auto"
    >
      <div
        v-for="stock in results"
        :key="stock.symbol"
        @click="selectStock(stock)"
        class="px-3 py-2 hover:bg-gray-700 cursor-pointer flex justify-between text-sm"
      >
        <span>{{ stock.name }}</span>
        <span class="text-gray-400">{{ stock.symbol }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { searchStock } from '../services/api.js'

const emit = defineEmits(['select'])

const keyword = ref('')
const results = ref([])
const showDropdown = ref(false)
let searchTimer = null

function onSearch() {
  if (searchTimer) clearTimeout(searchTimer)
  if (!keyword.value.trim()) {
    results.value = []
    return
  }
  searchTimer = setTimeout(async () => {
    try {
      results.value = await searchStock(keyword.value)
    } catch (e) {
      results.value = []
    }
  }, 300)
}

function selectStock(stock) {
  keyword.value = `${stock.name} (${stock.symbol})`
  showDropdown.value = false
  emit('select', stock)
}
</script>
