import { ref } from 'vue'
import { sendChat } from '../services/api.js'

export function useChat() {
  const chatHistory = ref([])
  const isLoading = ref(false)
  const currentChartData = ref(null)

  async function sendMessage(message) {
    chatHistory.value.push({ role: 'user', content: message })
    isLoading.value = true

    try {
      const result = await sendChat(message)
      chatHistory.value.push({ role: 'assistant', content: result.response })
      if (result.chart_data && Object.keys(result.chart_data).length > 0) {
        currentChartData.value = result.chart_data
      }
      return result
    } catch (error) {
      chatHistory.value.push({
        role: 'assistant',
        content: `请求失败: ${error.message}`,
      })
      return null
    } finally {
      isLoading.value = false
    }
  }

  function clearHistory() {
    chatHistory.value = []
    currentChartData.value = null
  }

  return { chatHistory, isLoading, currentChartData, sendMessage, clearHistory }
}
