import { defineStore } from 'pinia'
import { pushApi } from '@/utils/api'

export const usePushStore = defineStore('push', {
  state: () => ({
    devices: [],
    records: [],
    currentDevice: null,
    statistics: null,
    testResult: null,
    pushResult: null,
    loading: false,
    error: null
  }),

  getters: {
    activeDevices: (state) => state.devices.filter(d => d.is_active),
    deviceById: (state) => (id) => state.devices.find(d => d.device_id === id),
    sentRecords: (state) => state.records.filter(r => r.status === 'sent'),
    failedRecords: (state) => state.records.filter(r => r.status === 'failed')
  },

  actions: {
    async fetchDevices(params = {}) {
      this.loading = true
      this.error = null
      try {
        this.devices = await pushApi.getDevices(params)
        return this.devices
      } catch (e) {
        this.error = e.message || '获取设备列表失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async registerDevice(params) {
      this.loading = true
      this.error = null
      try {
        const result = await pushApi.registerDevice(params)
        await this.fetchDevices()
        return result
      } catch (e) {
        this.error = e.message || '注册设备失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async unregisterDevice(deviceId) {
      this.loading = true
      this.error = null
      try {
        await pushApi.unregisterDevice(deviceId)
        await this.fetchDevices()
        return true
      } catch (e) {
        this.error = e.message || '注销设备失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async updateDevice(deviceId, updates) {
      this.loading = true
      this.error = null
      try {
        const result = await pushApi.updateDevice(deviceId, updates)
        await this.fetchDevices()
        return result
      } catch (e) {
        this.error = e.message || '更新设备失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async pushToAll(params) {
      this.loading = true
      this.error = null
      try {
        this.pushResult = await pushApi.pushToAll(params)
        return this.pushResult
      } catch (e) {
        this.error = e.message || '推送失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async pushToDevice(deviceId, params) {
      this.loading = true
      this.error = null
      try {
        this.pushResult = await pushApi.pushToDevice(deviceId, params)
        return this.pushResult
      } catch (e) {
        this.error = e.message || '推送失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async pushToUser(userId, params) {
      this.loading = true
      this.error = null
      try {
        this.pushResult = await pushApi.pushToUser(userId, params)
        return this.pushResult
      } catch (e) {
        this.error = e.message || '推送失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async queuePush(params) {
      this.loading = true
      this.error = null
      try {
        const result = await pushApi.queuePush(params)
        return result
      } catch (e) {
        this.error = e.message || '队列推送失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchRecords(params = {}) {
      this.loading = true
      this.error = null
      try {
        this.records = await pushApi.getRecords(params)
        return this.records
      } catch (e) {
        this.error = e.message || '获取推送记录失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchStatistics(days = 7) {
      this.loading = true
      this.error = null
      try {
        this.statistics = await pushApi.getStatistics(days)
        return this.statistics
      } catch (e) {
        this.error = e.message || '获取统计数据失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async testConnection() {
      this.loading = true
      this.error = null
      try {
        this.testResult = await pushApi.testConnection()
        return this.testResult
      } catch (e) {
        this.error = e.message || '测试连接失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    clearPushResult() {
      this.pushResult = null
    }
  }
})
