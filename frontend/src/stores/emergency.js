import { defineStore } from 'pinia'
import { emergencyApi } from '@/utils/api'

export const useEmergencyStore = defineStore('emergency', {
  state: () => ({
    procedures: [],
    currentProcedure: null,
    activeResponses: [],
    responseHistory: [],
    currentResponse: null,
    statistics: null,
    loading: false,
    error: null
  }),

  getters: {
    enabledProcedures: (state) => state.procedures.filter(p => p.is_enabled),
    procedureById: (state) => (id) => state.procedures.find(p => p.procedure_id === id),
    responseById: (state) => (id) => {
      return [...state.activeResponses, ...state.responseHistory].find(r => r.response_id === id)
    }
  },

  actions: {
    async fetchProcedures(params = {}) {
      this.loading = true
      this.error = null
      try {
        this.procedures = await emergencyApi.getProcedures(params)
        return this.procedures
      } catch (e) {
        this.error = e.message || '获取预案列表失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchProcedure(procedureId) {
      this.loading = true
      this.error = null
      try {
        this.currentProcedure = await emergencyApi.getProcedure(procedureId)
        return this.currentProcedure
      } catch (e) {
        this.error = e.message || '获取预案详情失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async createProcedure(procedure) {
      this.loading = true
      this.error = null
      try {
        const result = await emergencyApi.createProcedure(procedure)
        await this.fetchProcedures()
        return result
      } catch (e) {
        this.error = e.message || '创建预案失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async updateProcedure(procedureId, updates) {
      this.loading = true
      this.error = null
      try {
        const result = await emergencyApi.updateProcedure(procedureId, updates)
        await this.fetchProcedures()
        return result
      } catch (e) {
        this.error = e.message || '更新预案失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async triggerEmergency(params) {
      this.loading = true
      this.error = null
      try {
        const result = await emergencyApi.triggerEmergency(params)
        await this.fetchActiveResponses()
        return result
      } catch (e) {
        this.error = e.message || '触发应急响应失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchActiveResponses() {
      this.loading = true
      this.error = null
      try {
        this.activeResponses = await emergencyApi.getActiveResponses()
        return this.activeResponses
      } catch (e) {
        this.error = e.message || '获取活跃响应失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchResponseHistory(params = {}) {
      this.loading = true
      this.error = null
      try {
        this.responseHistory = await emergencyApi.getResponseHistory(params)
        return this.responseHistory
      } catch (e) {
        this.error = e.message || '获取响应历史失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchResponse(responseId) {
      this.loading = true
      this.error = null
      try {
        this.currentResponse = await emergencyApi.getResponse(responseId)
        return this.currentResponse
      } catch (e) {
        this.error = e.message || '获取响应详情失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async updateResponseStatus(responseId, status, notes) {
      this.loading = true
      this.error = null
      try {
        const result = await emergencyApi.updateResponseStatus(responseId, status, notes)
        await this.fetchActiveResponses()
        await this.fetchResponseHistory()
        return result
      } catch (e) {
        this.error = e.message || '更新响应状态失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async addResponseNote(responseId, note) {
      try {
        const result = await emergencyApi.addResponseNote(responseId, note)
        await this.fetchResponse(responseId)
        return result
      } catch (e) {
        this.error = e.message || '添加备注失败'
        throw e
      }
    },

    async fetchStatistics(days = 7) {
      this.loading = true
      this.error = null
      try {
        this.statistics = await emergencyApi.getStatistics(days)
        return this.statistics
      } catch (e) {
        this.error = e.message || '获取统计数据失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    clearCurrent() {
      this.currentProcedure = null
      this.currentResponse = null
    }
  }
})
