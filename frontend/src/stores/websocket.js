import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { useAlertStore } from './alert'

export const useWebSocketStore = defineStore('websocket', () => {
  const ws = ref(null)
  const isConnected = ref(false)
  const isDetecting = ref(false)
  const messages = ref([])
  const latestDetection = ref(null)

  const statusText = computed(() => {
    if (isConnected.value) {
      return isDetecting.value ? '检测中' : '已连接'
    }
    return '未连接'
  })

  function connect() {
    if (ws.value && isConnected.value) {
      return
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/ws`

    try {
      ws.value = new WebSocket(wsUrl)

      ws.value.onopen = () => {
        console.log('WebSocket connected')
        isConnected.value = true
      }

      ws.value.onclose = () => {
        console.log('WebSocket disconnected')
        isConnected.value = false
        isDetecting.value = false
      }

      ws.value.onerror = (error) => {
        console.error('WebSocket error:', error)
      }

      ws.value.onmessage = (event) => {
        handleMessage(event.data)
      }
    } catch (error) {
      console.error('Failed to connect WebSocket:', error)
    }
  }

  function disconnect() {
    if (ws.value) {
      ws.value.close()
      ws.value = null
    }
    isConnected.value = false
    isDetecting.value = false
  }

  function sendMessage(type, data = {}) {
    if (ws.value && isConnected.value) {
      ws.value.send(JSON.stringify({ type, ...data }))
    }
  }

  function startDetection() {
    if (!isDetecting.value) {
      sendMessage('start_detection')
      isDetecting.value = true
    }
  }

  function stopDetection() {
    if (isDetecting.value) {
      sendMessage('stop_detection')
      isDetecting.value = false
    }
  }

  function acknowledgeAlert(alertId) {
    sendMessage('acknowledge_alert', { alert_id: alertId })
  }

  function handleMessage(data) {
    try {
      const message = JSON.parse(data)
      messages.value.push(message)

      if (messages.value.length > 100) {
        messages.value = messages.value.slice(-50)
      }

      switch (message.type) {
        case 'detection_result':
          latestDetection.value = message.data
          break

        case 'new_alert':
          const alertStore = useAlertStore()
          alertStore.addAlert(message.data)
          break

        case 'detection_started':
          isDetecting.value = true
          break

        case 'detection_stopped':
          isDetecting.value = false
          break

        case 'alert_acknowledged':
          const store = useAlertStore()
          store.markAsAcknowledged(message.alert_id)
          break
      }
    } catch (error) {
      console.error('Failed to parse WebSocket message:', error)
    }
  }

  return {
    ws,
    isConnected,
    isDetecting,
    messages,
    latestDetection,
    statusText,
    connect,
    disconnect,
    sendMessage,
    startDetection,
    stopDetection,
    acknowledgeAlert,
    handleMessage
  }
})
