import { defineStore } from 'pinia'
import { predictionApi } from '@/utils/api'

export const usePredictionStore = defineStore('prediction', {
  state: () => ({
    predictions: [],
    currentPrediction: null,
    predictionResult: null,
    highRiskPredictions: [],
    statistics: null,
    loading: false,
    error: null
  }),

  getters: {
    highRiskLocations: (state) => {
      return state.predictions.filter(p => p.predicted_risk_level >= 2)
    },
    predictionById: (state) => (id) => state.predictions.find(p => p.prediction_id === id)
  },

  actions: {
    async generatePrediction(params = {}) {
      this.loading = true
      this.error = null
      try {
        this.predictionResult = await predictionApi.generatePrediction(params)
        this.predictions = this.predictionResult.predictions || []
        return this.predictionResult
      } catch (e) {
        this.error = e.message || '生成预测失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchHistory(params = {}) {
      this.loading = true
      this.error = null
      try {
        this.predictions = await predictionApi.getHistory(params)
        return this.predictions
      } catch (e) {
        this.error = e.message || '获取预测历史失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchHighRisk(hoursAhead = 24) {
      this.loading = true
      this.error = null
      try {
        const data = await predictionApi.getHighRisk(hoursAhead)
        this.highRiskPredictions = data.predictions || []
        return this.highRiskPredictions
      } catch (e) {
        this.error = e.message || '获取高风险预测失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchPrediction(predictionId) {
      this.loading = true
      this.error = null
      try {
        this.currentPrediction = await predictionApi.getPrediction(predictionId)
        return this.currentPrediction
      } catch (e) {
        this.error = e.message || '获取预测详情失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchStatistics(days = 7) {
      this.loading = true
      this.error = null
      try {
        this.statistics = await predictionApi.getStatistics(days)
        return this.statistics
      } catch (e) {
        this.error = e.message || '获取统计数据失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    clearCurrentPrediction() {
      this.currentPrediction = null
    }
  }
})
