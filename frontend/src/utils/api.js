import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export const detectionApi = {
  testDetection: () => api.get('/detection/test'),
  batchDetection: (count = 10) => api.get(`/detection/batch?count=${count}`),
  getBehaviors: () => api.get('/detection/behaviors')
}

export const alertsApi = {
  getAlerts: (params = {}) => {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, value)
      }
    })
    const query = searchParams.toString()
    return api.get(`/alerts/${query ? '?' + query : ''}`)
  },
  getStatistics: (days = 7) => api.get(`/alerts/statistics?days=${days}`),
  getAlert: (alertId) => api.get(`/alerts/${alertId}`),
  acknowledge: (alertId) => api.put(`/alerts/${alertId}/acknowledge`),
  updateNotes: (alertId, notes) => api.put(`/alerts/${alertId}/notes?notes=${encodeURIComponent(notes)}`)
}

export const healthApi = {
  check: () => api.get('/health')
}

export default api
