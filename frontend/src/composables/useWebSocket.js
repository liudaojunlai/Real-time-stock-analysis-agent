import { ref, onMounted, onUnmounted } from 'vue'

export function useWebSocket() {
  const connected = ref(false)
  const messages = ref([])
  const latestQuotes = ref({})  // symbol -> latest quote data
  let ws = null
  let reconnectTimer = null
  let pingTimer = null

  function connect() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.host
    ws = new WebSocket(`${protocol}//${host}/ws/chat`)

    ws.onopen = () => {
      connected.value = true
      // 心跳保活
      pingTimer = setInterval(() => {
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'ping' }))
        }
      }, 30000)
    }

    ws.onclose = () => {
      connected.value = false
      if (pingTimer) clearInterval(pingTimer)
      reconnectTimer = setTimeout(connect, 3000)
    }

    ws.onerror = () => {
      connected.value = false
    }

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)

      if (data.type === 'price_update') {
        // 实时行情更新
        latestQuotes.value[data.data.symbol] = data.data
      } else if (data.type !== 'pong') {
        messages.value.push(data)
      }
    }
  }

  function send(data) {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(data))
    }
  }

  function watchSymbol(symbol) {
    send({ type: 'watch', symbol })
  }

  function unwatchSymbol(symbol) {
    send({ type: 'unwatch', symbol })
  }

  function clearMessages() {
    messages.value = []
  }

  onMounted(() => connect())
  onUnmounted(() => {
    if (reconnectTimer) clearTimeout(reconnectTimer)
    if (pingTimer) clearInterval(pingTimer)
    if (ws) ws.close()
  })

  return { connected, messages, latestQuotes, send, watchSymbol, unwatchSymbol, clearMessages }
}
