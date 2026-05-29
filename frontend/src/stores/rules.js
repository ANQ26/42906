import { defineStore } from 'pinia'
import { rulesApi } from '@/utils/api'

export const useRulesStore = defineStore('rules', {
  state: () => ({
    rules: [],
    currentRule: null,
    evaluationResults: [],
    availableOperators: [],
    availableFields: [],
    availableActions: [],
    statistics: null,
    loading: false,
    error: null
  }),

  getters: {
    enabledRules: (state) => state.rules.filter(r => r.is_enabled),
    ruleById: (state) => (id) => state.rules.find(r => r.rule_id === id),
    rulesByBehavior: (state) => (behaviorType) => {
      return state.rules.filter(r => r.behavior_type === behaviorType)
    }
  },

  actions: {
    async fetchRules(params = {}) {
      this.loading = true
      this.error = null
      try {
        this.rules = await rulesApi.getRules(params)
        return this.rules
      } catch (e) {
        this.error = e.message || '获取规则列表失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchRule(ruleId) {
      this.loading = true
      this.error = null
      try {
        this.currentRule = await rulesApi.getRule(ruleId)
        return this.currentRule
      } catch (e) {
        this.error = e.message || '获取规则详情失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async createRule(rule) {
      this.loading = true
      this.error = null
      try {
        const result = await rulesApi.createRule(rule)
        await this.fetchRules()
        return result
      } catch (e) {
        this.error = e.message || '创建规则失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async updateRule(ruleId, updates) {
      this.loading = true
      this.error = null
      try {
        const result = await rulesApi.updateRule(ruleId, updates)
        await this.fetchRules()
        return result
      } catch (e) {
        this.error = e.message || '更新规则失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async deleteRule(ruleId) {
      this.loading = true
      this.error = null
      try {
        await rulesApi.deleteRule(ruleId)
        await this.fetchRules()
        return true
      } catch (e) {
        this.error = e.message || '删除规则失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async toggleRule(ruleId, isEnabled) {
      try {
        const result = await rulesApi.toggleRule(ruleId, isEnabled)
        await this.fetchRules()
        return result
      } catch (e) {
        this.error = e.message || '切换规则状态失败'
        throw e
      }
    },

    async evaluateRules(data) {
      this.loading = true
      this.error = null
      try {
        this.evaluationResults = await rulesApi.evaluateRules(data)
        return this.evaluationResults
      } catch (e) {
        this.error = e.message || '评估规则失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async evaluateRule(ruleId, data) {
      this.loading = true
      this.error = null
      try {
        const result = await rulesApi.evaluateRule(ruleId, data)
        return result
      } catch (e) {
        this.error = e.message || '评估规则失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    async fetchOperators() {
      try {
        const data = await rulesApi.getOperators()
        this.availableOperators = data.operators || []
        return this.availableOperators
      } catch (e) {
        this.error = e.message || '获取操作符失败'
        throw e
      }
    },

    async fetchFields() {
      try {
        const data = await rulesApi.getFields()
        this.availableFields = data.fields || []
        return this.availableFields
      } catch (e) {
        this.error = e.message || '获取字段列表失败'
        throw e
      }
    },

    async fetchActions() {
      try {
        const data = await rulesApi.getActions()
        this.availableActions = data.actions || []
        return this.availableActions
      } catch (e) {
        this.error = e.message || '获取动作列表失败'
        throw e
      }
    },

    async fetchStatistics(days = 7) {
      this.loading = true
      this.error = null
      try {
        this.statistics = await rulesApi.getStatistics(days)
        return this.statistics
      } catch (e) {
        this.error = e.message || '获取统计数据失败'
        throw e
      } finally {
        this.loading = false
      }
    },

    clearCurrentRule() {
      this.currentRule = null
      this.evaluationResults = []
    }
  }
})
