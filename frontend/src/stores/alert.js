import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { alertsApi } from '@/utils/api'

export const useAlertStore = defineStore('alert', () => {
  const alerts = ref([])
  const statistics = ref(null)
  const loading = ref(false)
  const notificationQueue = ref([])

  const unacknowledgedCount = computed(() => {
    return alerts.value.filter(a => !a.is_acknowledged).length
  })

  const highRiskCount = computed(() => {
    return alerts.value.filter(a => a.risk_level === 3 && !a.is_acknowledged).length
  })

  const groupedByRisk = computed(() => {
    const groups = { high: [], medium: [], low: [] }
    alerts.value.forEach(alert => {
      if (alert.risk_level === 3) groups.high.push(alert)
      else if (alert.risk_level === 2) groups.medium.push(alert)
      else groups.low.push(alert)
    })
    return groups
  })

  async function fetchAlerts(params = {}) {
    loading.value = true
    try {
      const data = await alertsApi.getAlerts(params)
      alerts.value = data
      return data
    } catch (error) {
      console.error('Failed to fetch alerts:', error)
      return []
    } finally {
      loading.value = false
    }
  }

  async function fetchStatistics(days = 7) {
    try {
      const data = await alertsApi.getStatistics(days)
      statistics.value = data
      return data
    } catch (error) {
      console.error('Failed to fetch statistics:', error)
      return null
    }
  }

  function addAlert(alert) {
    alerts.value.unshift(alert)
    notificationQueue.value.push(alert)
    
    if (notificationQueue.value.length > 10) {
      notificationQueue.value = notificationQueue.value.slice(-10)
    }
    
    if (alerts.value.length > 500) {
      alerts.value = alerts.value.slice(0, 500)
    }
  }

  function markAsAcknowledged(alertId) {
    const alert = alerts.value.find(a => a.alert_id === alertId)
    if (alert) {
      alert.is_acknowledged = true
    }
  }

  async function acknowledgeAlert(alertId) {
    try {
      const updated = await alertsApi.acknowledge(alertId)
      markAsAcknowledged(alertId)
      return updated
    } catch (error) {
      console.error('Failed to acknowledge alert:', error)
      throw error
    }
  }

  function removeNotification(alertId) {
    const index = notificationQueue.value.findIndex(n => n.alert_id === alertId)
    if (index > -1) {
      notificationQueue.value.splice(index, 1)
    }
  }

  function clearAllNotifications() {
    notificationQueue.value = []
  }

  return {
    alerts,
    statistics,
    loading,
    notificationQueue,
    unacknowledgedCount,
    highRiskCount,
    groupedByRisk,
    fetchAlerts,
    fetchStatistics,
    addAlert,
    markAsAcknowledged,
    acknowledgeAlert,
    removeNotification,
    clearAllNotifications
  }
})
