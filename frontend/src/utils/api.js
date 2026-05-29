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

export const trackingApi = {
  getCameras: (isActive) => {
    const params = isActive !== undefined ? `?is_active=${isActive}` : ''
    return api.get(`/tracking/cameras${params}`)
  },
  getCamera: (cameraId) => api.get(`/tracking/cameras/${cameraId}`),
  getTracks: (params = {}) => {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, value)
      }
    })
    const query = searchParams.toString()
    return api.get(`/tracking/tracks${query ? '?' + query : ''}`)
  },
  getTrack: (trackId) => api.get(`/tracking/tracks/${trackId}`),
  getTrackTimeline: (trackId) => api.get(`/tracking/tracks/${trackId}/timeline`),
  getTrackHeatmap: (trackId) => api.get(`/tracking/tracks/${trackId}/heatmap`),
  simulateTracking: () => api.post('/tracking/simulate'),
  endTrack: (trackId) => api.post(`/tracking/tracks/${trackId}/end`),
  getStatistics: (hours = 24) => api.get(`/tracking/statistics?hours=${hours}`),
  crossCameraTrack: (personId, fromCameraId, toCameraId) => 
    api.post(`/tracking/cross-track?person_id=${personId}&from_camera_id=${fromCameraId}&to_camera_id=${toCameraId}`)
}

export const predictionApi = {
  generatePrediction: (params = {}) => {
    const { location, hours_ahead = 24, model_type = 'arima' } = params
    const searchParams = new URLSearchParams()
    if (location) searchParams.append('location', location)
    searchParams.append('hours_ahead', hours_ahead)
    searchParams.append('model_type', model_type)
    return api.post(`/prediction/generate?${searchParams.toString()}`)
  },
  getHistory: (params = {}) => {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, value)
      }
    })
    const query = searchParams.toString()
    return api.get(`/prediction/history${query ? '?' + query : ''}`)
  },
  getHighRisk: (hoursAhead = 24) => api.get(`/prediction/high-risk?hours_ahead=${hoursAhead}`),
  getPrediction: (predictionId) => api.get(`/prediction/${predictionId}`),
  getStatistics: (days = 7) => api.get(`/prediction/statistics?days=${days}`)
}

export const emergencyApi = {
  getProcedures: (params = {}) => {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, value)
      }
    })
    const query = searchParams.toString()
    return api.get(`/emergency/procedures${query ? '?' + query : ''}`)
  },
  getProcedure: (procedureId) => api.get(`/emergency/procedures/${procedureId}`),
  createProcedure: (procedure) => api.post('/emergency/procedures', procedure),
  updateProcedure: (procedureId, updates) => api.put(`/emergency/procedures/${procedureId}`, updates),
  triggerEmergency: (params = {}) => {
    const { procedure_id, alert_id, operator } = params
    const searchParams = new URLSearchParams()
    searchParams.append('procedure_id', procedure_id)
    if (alert_id) searchParams.append('alert_id', alert_id)
    if (operator) searchParams.append('operator', operator)
    return api.post(`/emergency/trigger?${searchParams.toString()}`)
  },
  getActiveResponses: () => api.get('/emergency/responses/active'),
  getResponseHistory: (params = {}) => {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, value)
      }
    })
    const query = searchParams.toString()
    return api.get(`/emergency/responses/history${query ? '?' + query : ''}`)
  },
  getResponse: (responseId) => api.get(`/emergency/responses/${responseId}`),
  updateResponseStatus: (responseId, status, notes) => {
    const searchParams = new URLSearchParams()
    searchParams.append('status', status)
    if (notes) searchParams.append('notes', notes)
    return api.put(`/emergency/responses/${responseId}/status?${searchParams.toString()}`)
  },
  addResponseNote: (responseId, note) => api.post(`/emergency/responses/${responseId}/notes`, { note }),
  getStatistics: (days = 7) => api.get(`/emergency/statistics?days=${days}`)
}

export const rulesApi = {
  getRules: (params = {}) => {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, value)
      }
    })
    const query = searchParams.toString()
    return api.get(`/rules/${query ? '?' + query : ''}`)
  },
  getRule: (ruleId) => api.get(`/rules/${ruleId}`),
  createRule: (rule) => api.post('/rules/', rule),
  updateRule: (ruleId, updates) => api.put(`/rules/${ruleId}`, updates),
  deleteRule: (ruleId) => api.delete(`/rules/${ruleId}`),
  toggleRule: (ruleId, isEnabled) => api.put(`/rules/${ruleId}/toggle`, { is_enabled: isEnabled }),
  evaluateRules: (data) => api.post('/rules/evaluate', data),
  evaluateRule: (ruleId, data) => api.post(`/rules/${ruleId}/evaluate`, data),
  executeActions: (evaluationResults, context) => 
    api.post('/rules/execute', { evaluation_results: evaluationResults, context }),
  getOperators: () => api.get('/rules/operators'),
  getFields: () => api.get('/rules/fields'),
  getActions: () => api.get('/rules/actions'),
  getStatistics: (days = 7) => api.get(`/rules/statistics?days=${days}`)
}

export const pushApi = {
  getDevices: (params = {}) => {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, value)
      }
    })
    const query = searchParams.toString()
    return api.get(`/push/devices${query ? '?' + query : ''}`)
  },
  registerDevice: (params = {}) => {
    const { device_name, device_type, push_token, user_id } = params
    const searchParams = new URLSearchParams()
    searchParams.append('device_name', device_name)
    searchParams.append('device_type', device_type)
    searchParams.append('push_token', push_token)
    if (user_id) searchParams.append('user_id', user_id)
    return api.post(`/push/devices/register?${searchParams.toString()}`)
  },
  unregisterDevice: (deviceId) => api.post(`/push/devices/${deviceId}/unregister`),
  updateDevice: (deviceId, updates) => api.put(`/push/devices/${deviceId}`, updates),
  pushToAll: (params = {}) => {
    const { title, body, alert_id, risk_level } = params
    const searchParams = new URLSearchParams()
    searchParams.append('title', title)
    searchParams.append('body', body)
    if (alert_id) searchParams.append('alert_id', alert_id)
    if (risk_level) searchParams.append('risk_level', risk_level)
    return api.post(`/push/send/all?${searchParams.toString()}`)
  },
  pushToDevice: (deviceId, params = {}) => {
    const { title, body, alert_id, risk_level } = params
    const searchParams = new URLSearchParams()
    searchParams.append('title', title)
    searchParams.append('body', body)
    if (alert_id) searchParams.append('alert_id', alert_id)
    if (risk_level) searchParams.append('risk_level', risk_level)
    return api.post(`/push/send/${deviceId}?${searchParams.toString()}`)
  },
  pushToUser: (userId, params = {}) => {
    const { title, body, alert_id, risk_level } = params
    const searchParams = new URLSearchParams()
    searchParams.append('title', title)
    searchParams.append('body', body)
    if (alert_id) searchParams.append('alert_id', alert_id)
    if (risk_level) searchParams.append('risk_level', risk_level)
    return api.post(`/push/send/user/${userId}?${searchParams.toString()}`)
  },
  queuePushToAll: (params = {}) => {
    const { title, body, alert_id, risk_level } = params
    const searchParams = new URLSearchParams()
    searchParams.append('title', title)
    searchParams.append('body', body)
    if (alert_id) searchParams.append('alert_id', alert_id)
    if (risk_level) searchParams.append('risk_level', risk_level)
    return api.post(`/push/queue/all?${searchParams.toString()}`)
  },
  getRecords: (params = {}) => {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, value)
      }
    })
    const query = searchParams.toString()
    return api.get(`/push/records${query ? '?' + query : ''}`)
  },
  getStatistics: (days = 7) => api.get(`/push/statistics?days=${days}`),
  testConnection: () => api.get('/push/test')
}

export default api
