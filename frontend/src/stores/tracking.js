import { defineStore } from 'pinia'
import { trackingApi } from '@/utils/api'

export const useTrackingStore = defineStore('tracking', {
  state: () => ({
    cameras: [],
    tracks: [],
    activeTracks: [],
    currentTrack: null,
    trackTimeline: [],
    trackHeatmap: [],
    statistics: null,
    loading: false,
    error: null
  }),

  getters: {
    activeCameras: (state) => state.cameras.filter(c => c.is_active),
    trackById: (state) => (id) => state.tracks.find(t => t.track_id === id),
    cameraById: (state) => (id) => state.cameras.find(c => c.camera_id === id)
  },

  actions: {
    async fetchCameras() {
      this.loading = true
      this.error = null
      try {
        this.cameras = await trackingApi.getCameras()
        return this.cameras
      } catch (e) {
        this.error = e.message || '获取摄像头列表失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchTracks(params = {}) {
      this.loading = true
      this.error = null
      try {
        this.tracks = await trackingApi.getTracks(params)
        return this.tracks
      } catch (e) {
        this.error = e.message || '获取追踪列表失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchActiveTracks() {
      return this.fetchTracks({ status: 'active' })
    },

    async fetchTrack(trackId) {
      this.loading = true
      this.error = null
      try {
        this.currentTrack = await trackingApi.getTrack(trackId)
        return this.currentTrack
      } catch (e) {
        this.error = e.message || '获取追踪详情失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchTrackTimeline(trackId) {
      this.loading = true
      this.error = null
      try {
        const data = await trackingApi.getTrackTimeline(trackId)
        this.trackTimeline = data.timeline || []
        return this.trackTimeline
      } catch (e) {
        this.error = e.message || '获取轨迹时间线失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchTrackHeatmap(trackId) {
      this.loading = true
      this.error = null
      try {
        const data = await trackingApi.getTrackHeatmap(trackId)
        this.trackHeatmap = data.heatmap || []
        return this.trackHeatmap
      } catch (e) {
        this.error = e.message || '获取轨迹热力图失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async simulateTracking() {
      this.loading = true
      this.error = null
      try {
        const results = await trackingApi.simulateTracking()
        await this.fetchActiveTracks()
        return results
      } catch (e) {
        this.error = e.message || '模拟追踪失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async endTrack(trackId) {
      try {
        const result = await trackingApi.endTrack(trackId)
        await this.fetchTracks()
        return result
      } catch (e) {
        this.error = e.message || '结束追踪失败'
        throw e
      }
    },

    async fetchStatistics(hours = 24) {
      this.loading = true
      this.error = null
      try {
        this.statistics = await trackingApi.getStatistics(hours)
        return this.statistics
      } catch (e) {
        this.error = e.message || '获取统计数据失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    clearCurrentTrack() {
      this.currentTrack = null
      this.trackTimeline = []
      this.trackHeatmap = []
    }
  }
})
