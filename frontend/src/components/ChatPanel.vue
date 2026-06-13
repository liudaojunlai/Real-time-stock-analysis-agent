<template>
  <div class="flex flex-col h-full">
    <!-- Chat Header -->
    <div class="flex items-center justify-between px-4 py-2 border-b border-gray-700">
      <span class="text-sm font-medium">AI 分析师</span>
      <button @click="$emit('clear')" class="text-xs text-gray-400 hover:text-white">清空</button>
    </div>

    <!-- Messages -->
    <div ref="messagesRef" class="flex-1 overflow-y-auto p-4 space-y-3">
      <div v-if="messages.length === 0" class="text-center text-gray-500 mt-8">
        <p class="text-lg mb-2">欢迎使用股票分析 Agent</p>
        <p class="text-sm">试试问我：</p>
        <div class="mt-3 space-y-2">
          <button
            v-for="q in quickQuestions"
            :key="q"
            @click="$emit('send', q)"
            class="block w-full text-left px-3 py-2 bg-gray-800 rounded text-sm hover:bg-gray-700 transition"
          >
            {{ q }}
          </button>
        </div>
      </div>
      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        :class="['chat-message', msg.role]"
      >
        <div v-if="msg.role === 'user'" class="text-sm">{{ msg.content }}</div>
        <div v-else class="text-sm whitespace-pre-wrap" v-html="renderMarkdown(msg.content)"></div>
      </div>
      <div v-if="isLoading" class="chat-message assistant">
        <div class="flex items-center gap-2 text-sm text-gray-400">
          <span class="animate-pulse">分析中...</span>
        </div>
      </div>
    </div>

    <!-- Input -->
    <div class="p-3 border-t border-gray-700">
      <div class="flex gap-2">
        <input
          v-model="inputMessage"
          @keydown.enter="handleSend"
          placeholder="输入你的问题..."
          class="flex-1 bg-gray-700 text-white px-3 py-2 rounded text-sm outline-none focus:ring-1 focus:ring-blue-500"
          :disabled="isLoading"
        />
        <button
          @click="handleSend"
          :disabled="isLoading || !inputMessage.trim()"
          class="px-4 py-2 bg-blue-600 text-white rounded text-sm hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          发送
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import { marked } from 'marked'

const props = defineProps({
  messages: Array,
  isLoading: Boolean,
})

const emit = defineEmits(['send', 'clear'])

const inputMessage = ref('')
const messagesRef = ref(null)

const quickQuestions = [
  '分析一下贵州茅台最近的走势',
  '帮我找出今天放量突破的股票',
  '比较一下宁德时代和比亚迪的估值',
  '600519 的MACD和KDJ指标怎么样',
]

function handleSend() {
  if (!inputMessage.value.trim() || props.isLoading) return
  emit('send', inputMessage.value.trim())
  inputMessage.value = ''
}

function renderMarkdown(content) {
  if (!content) return ''
  return marked(content, { breaks: true })
}

watch(() => props.messages?.length, () => {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
})
</script>
