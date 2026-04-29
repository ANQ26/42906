<template>
  <div class="history-page">
    <div class="page-header">
      <h1>历史记录</h1>
      <div class="header-actions">
        <el-button type="primary" @click="exportData">
          <el-icon><Download /></el-icon>
          导出数据
        </el-button>
        <el-button @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>
    
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" label-position="left">
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="filterForm.date_range"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            :shortcuts="dateShortcuts"
          />
        </el-form-item>
        
        <el-form-item label="行为类型">
          <el-select v-model="filterForm.behavior_type" placeholder="全部" clearable>
            <el-option
              v-for="behavior in behaviorTypes"
              :key="behavior.id"
              :value="behavior.id"
              :label="behavior.name"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="风险等级">
          <el-select v-model="filterForm.risk_level" placeholder="全部" clearable>
            <el-option :value="3" label="高风险" />
            <el-option :value="2" label="中风险" />
            <el-option :value="1" label="低风险" />
          </el-select>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="applyFilters">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <el-row :gutter="20" class="chart-row">
      <el-col :xs="24" :lg="12">
        <el-card class="chart-card">
          <template #header>
            <span>每日告警趋势</span>
          </template>
          <div ref="dailyChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      
      <el-col :xs="24" :lg="12">
        <el-card class="chart-card">
          <template #header>
            <span>行为类型统计</span>
          </template>
          <div ref="behaviorChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card class="timeline-card">
      <template #header>
        <div class="timeline-header">
          <span>事件时间线</span>
          <div class="view-toggle">
            <el-radio-group v-model="viewMode" size="small">
              <el-radio-button value="timeline">时间线</el-radio-button>
              <el-radio-button value="table">表格</el-radio-button>
            </el-radio-group>
          </div>
        </div>
      </template>
      
      <div v-if="viewMode === 'timeline'" class="timeline-container">
        <el-timeline>
          <el-timeline-item
            v-for="(group, dateKey) in groupedAlerts"
            :key="dateKey"
            :timestamp="dateKey"
            placement="top"
          >
            <el-card shadow="never" class="day-alerts-card">
              <template #header>
                <div class="day-header">
                  <span class="date-label">{{ dateKey }}</span>
                  <el-tag size="small">
                    {{ group.length }} 条记录
                  </el-tag>
                </div>
              </template>
              
              <div class="day-alerts-list">
                <div
                  v-for="alert in group"
                  :key="alert.alert_id"
                  class="alert-item"
                  :class="`risk-${alert.risk_level}`"
                  @click="showAlertDetail(alert)"
                >
                  <div class="alert-time">
                    {{ formatTime(alert.timestamp, 'HH:mm:ss') }}
                  </div>
                  <div class="alert-content">
                    <div class="alert-title">
                      <el-tag :type="riskTagType(alert.risk_level)" size="small">
                        {{ alert.behavior_name }}
                      </el-tag>
                      <span class="risk-level">{{ riskLevelText(alert.risk_level) }}</span>
                    </div>
                    <p class="alert-summary" v-if="alert.semantic_analysis?.event_summary">
                      {{ alert.semantic_analysis.event_summary }}
                    </p>
                    <div class="alert-meta">
                      <span v-if="alert.location" class="alert-location">
                        <el-icon><Location /></el-icon>
                        {{ alert.location }}
                      </span>
                      <span class="alert-status">
                        <el-tag :type="alert.is_acknowledged ? 'success' : 'info'" size="small" effect="plain">
                          {{ alert.is_acknowledged ? '已处理' : '未处理' }}
                        </el-tag>
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </el-card>
          </el-timeline-item>
        </el-timeline>
        
        <el-empty v-if="!Object.keys(groupedAlerts).length" description="暂无历史记录" />
      </div>
      
      <div v-else class="table-container">
        <el-table
          :data="filteredAlerts"
          style="width: 100%"
          v-loading="loading"
          @row-click="showAlertDetail"
        >
          <el-table-column prop="timestamp" label="时间" width="160">
            <template #default="{ row }">
              {{ formatTime(row.timestamp, 'YYYY-MM-DD HH:mm:ss') }}
            </template>
          </el-table-column>
          <el-table-column prop="behavior_name" label="行为类型" width="120">
            <template #default="{ row }">
              <el-tag :type="riskTagType(row.risk_level)" size="small">
                {{ row.behavior_name }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="risk_level" label="风险等级" width="100">
            <template #default="{ row }">
              <span :class="`risk-text risk-${row.risk_level}`">
                {{ riskLevelText(row.risk_level) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="location" label="位置" width="120">
            <template #default="{ row }">
              {{ row.location || '未知' }}
            </template>
          </el-table-column>
          <el-table-column prop="is_acknowledged" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.is_acknowledged ? 'success' : 'info'" size="small">
                {{ row.is_acknowledged ? '已处理' : '未处理' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="confidence" label="置信度" width="100">
            <template #default="{ row }">
              {{ (row.confidence * 100).toFixed(1) }}%
            </template>
          </el-table-column>
        </el-table>
        
        <div class="pagination-container">
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[20, 50, 100, 200]"
            :total="filteredAlerts.length"
            layout="total, sizes, prev, pager, next, jumper"
          />
        </div>
      </div>
    </el-card>
    
    <el-dialog
      v-model="detailVisible"
      title="告警详情"
      width="700px"
      destroy-on-close
    >
      <el-descriptions :column="2" border v-if="selectedAlert">
        <el-descriptions-item label="告警ID" :span="2">
          {{ selectedAlert.alert_id }}
        </el-descriptions-item>
        <el-descriptions-item label="检测时间">
          {{ formatTime(selectedAlert.timestamp, 'YYYY-MM-DD HH:mm:ss') }}
        </el-descriptions-item>
        <el-descriptions-item label="检测位置">
          {{ selectedAlert.location || '未知' }}
        </el-descriptions-item>
        <el-descriptions-item label="行为类型">
          <el-tag :type="riskTagType(selectedAlert.risk_level)">
            {{ selectedAlert.behavior_name }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="风险等级">
          <span :class="`risk-text risk-${selectedAlert.risk_level}`" style="font-weight: 600;">
            {{ riskLevelText(selectedAlert.risk_level) }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="检测置信度">
          {{ (selectedAlert.confidence * 100).toFixed(1) }}%
        </el-descriptions-item>
        <el-descriptions-item label="处理状态">
          <el-tag :type="selectedAlert.is_acknowledged ? 'success' : 'danger'">
            {{ selectedAlert.is_acknowledged ? '已处理' : '待处理' }}
          </el-tag>
        </el-descriptions-item>
        
        <template v-if="selectedAlert.semantic_analysis">
          <el-descriptions-item label="事件描述" :span="2">
            {{ selectedAlert.semantic_analysis.event_summary }}
          </el-descriptions-item>
          <el-descriptions-item label="风险描述" :span="2">
            {{ selectedAlert.semantic_analysis.risk_description }}
          </el-descriptions-item>
          <el-descriptions-item label="建议措施" :span="2">
            <ol style="margin: 0; padding-left: 20px;">
              <li
                v-for="(action, index) in selectedAlert.semantic_analysis.suggested_actions"
                :key="index"
                style="margin: 4px 0; color: #374151;"
              >
                {{ action }}
              </li>
            </ol>
          </el-descriptions-item>
        </template>
        
        <el-descriptions-item label="备注" :span="2" v-if="selectedAlert.notes">
          {{ selectedAlert.notes }}
        </el-descriptions-item>
      </el-descriptions>
      
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useAlertStore } from '@/stores/alert'
import { detectionApi } from '@/utils/api'
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import { ElMessage } from 'element-plus'

const alertStore = useAlertStore()

const viewMode = ref('timeline')
const loading = ref(false)
const detailVisible = ref(false)
const selectedAlert = ref(null)
const currentPage = ref(1)
const pageSize = ref(20)
const dailyChartRef = ref(null)
const behaviorChartRef = ref(null)
const dailyChart = ref(null)
const behaviorChart = ref(null)
const behaviorTypes = ref([])

const filterForm = ref({
  date_range: null,
  behavior_type: null,
  risk_level: null
})

const dateShortcuts = [
  {
    text: '最近一周',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 7)
      return [start, end]
    }
  },
  {
    text: '最近一个月',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 30)
      return [start, end]
    }
  },
  {
    text: '最近三个月',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 90)
      return [start, end]
    }
  }
]

const filteredAlerts = computed(() => {
  let alerts = alertStore.alerts
  
  if (filterForm.value.date_range && filterForm.value.date_range.length === 2) {
    const [start, end] = filterForm.value.date_range
    const startDate = dayjs(start).startOf('day')
    const endDate = dayjs(end).endOf('day')
    
    alerts = alerts.filter(a => {
      const time = dayjs(a.timestamp)
      return time.isAfter(startDate) && time.isBefore(endDate)
    })
  }
  
  if (filterForm.value.behavior_type) {
    alerts = alerts.filter(a => a.behavior_type === filterForm.value.behavior_type)
  }
  
  if (filterForm.value.risk_level !== null) {
    alerts = alerts.filter(a => a.risk_level === filterForm.value.risk_level)
  }
  
  return alerts
})

const groupedAlerts = computed(() => {
  const groups = {}
  
  filteredAlerts.value.forEach(alert => {
    const dateKey = dayjs(alert.timestamp).format('YYYY-MM-DD')
    if (!groups[dateKey]) {
      groups[dateKey] = []
    }
    groups[dateKey].push(alert)
  })
  
  Object.keys(groups).forEach(key => {
    groups[key].sort((a, b) => 
      dayjs(b.timestamp).valueOf() - dayjs(a.timestamp).valueOf()
    )
  })
  
  const sortedGroups = {}
  Object.keys(groups).sort((a, b) => b.localeCompare(a)).forEach(key => {
    sortedGroups[key] = groups[key]
  })
  
  return sortedGroups
})

function riskTagType(level) {
  const types = { 1: 'info', 2: 'warning', 3: 'danger' }
  return types[level] || 'info'
}

function riskLevelText(level) {
  const map = { 1: '低风险', 2: '中风险', 3: '高风险' }
  return map[level] || '未知'
}

function formatTime(timestamp, format = 'YYYY-MM-DD HH:mm:ss') {
  return dayjs(timestamp).format(format)
}

function applyFilters() {
  currentPage.value = 1
}

function resetFilters() {
  filterForm.value = {
    date_range: null,
    behavior_type: null,
    risk_level: null
  }
  currentPage.value = 1
}

function refreshData() {
  loading.value = true
  alertStore.fetchAlerts({ limit: 1000 })
    .then(() => {
      ElMessage.success('数据已刷新')
    })
    .finally(() => {
      loading.value = false
    })
}

function exportData() {
  if (filteredAlerts.value.length === 0) {
    ElMessage.warning('没有可导出的数据')
    return
  }
  
  const csvContent = [
    ['时间', '行为类型', '风险等级', '位置', '状态', '置信度', '事件描述'].join(','),
    ...filteredAlerts.value.map(alert => [
      formatTime(alert.timestamp),
      alert.behavior_name,
      riskLevelText(alert.risk_level),
      alert.location || '未知',
      alert.is_acknowledged ? '已处理' : '未处理',
      `${(alert.confidence * 100).toFixed(1)}%`,
      `"${alert.semantic_analysis?.event_summary || ''}"`
    ].join(','))
  ].join('\n')
  
  const blob = new Blob(['\ufeff' + csvContent], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `告警记录_${dayjs().format('YYYYMMDD')}.csv`
  link.click()
  URL.revokeObjectURL(url)
  
  ElMessage.success('导出成功')
}

function showAlertDetail(alert) {
  selectedAlert.value = alert
  detailVisible.value = true
}

function initDailyChart() {
  if (!dailyChartRef.value) return
  
  if (dailyChart.value) {
    dailyChart.value.dispose()
  }
  
  dailyChart.value = echarts.init(dailyChartRef.value)
  
  const dateCounts = {}
  filteredAlerts.value.forEach(alert => {
    const date = dayjs(alert.timestamp).format('MM-DD')
    dateCounts[date] = (dateCounts[date] || 0) + 1
  })
  
  const dates = Object.keys(dateCounts).sort()
  const data = dates.map(d => dateCounts[d])
  
  const option = {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e5e7eb'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { rotate: 45 },
      axisLine: { lineStyle: { color: '#e5e7eb' } }
    },
    yAxis: {
      type: 'value',
      axisLine: { show: false },
      splitLine: { lineStyle: { color: '#f3f4f6' } }
    },
    series: [{
      type: 'bar',
      data: data,
      itemStyle: {
        color: {
          type: 'linear',
          x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: '#667eea' },
            { offset: 1, color: '#764ba2' }
          ]
        },
        borderRadius: [4, 4, 0, 0]
      }
    }]
  }
  
  dailyChart.value.setOption(option)
}

function initBehaviorChart() {
  if (!behaviorChartRef.value) return
  
  if (behaviorChart.value) {
    behaviorChart.value.dispose()
  }
  
  behaviorChart.value = echarts.init(behaviorChartRef.value)
  
  const behaviorCounts = {}
  filteredAlerts.value.forEach(alert => {
    behaviorCounts[alert.behavior_name] = (behaviorCounts[alert.behavior_name] || 0) + 1
  })
  
  const data = Object.entries(behaviorCounts).map(([name, value]) => ({ name, value }))
  
  const colors = ['#667eea', '#f093fb', '#4facfe', '#43e97b', '#fa709a', '#fee140']
  
  const option = {
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e5e7eb'
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center',
      textStyle: { color: '#6b7280', fontSize: 12 }
    },
    color: colors,
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['35%', '50%'],
      avoidLabelOverlap: false,
      itemStyle: {
        borderRadius: 8,
        borderColor: '#fff',
        borderWidth: 2
      },
      label: { show: false },
      emphasis: {
        label: { show: true, fontSize: 13, fontWeight: 'bold' }
      },
      data: data.length ? data : [{ name: '暂无数据', value: 1 }]
    }]
  }
  
  behaviorChart.value.setOption(option)
}

function initCharts() {
  nextTick(() => {
    initDailyChart()
    initBehaviorChart()
  })
}

const handleResize = () => {
  dailyChart.value?.resize()
  behaviorChart.value?.resize()
}

watch(
  () => filteredAlerts.value,
  () => {
    initCharts()
  },
  { deep: true }
)

onMounted(async () => {
  try {
    const data = await detectionApi.getBehaviors()
    behaviorTypes.value = data.behaviors || []
  } catch (error) {
    console.error('Failed to fetch behavior types:', error)
  }
  
  alertStore.fetchAlerts({ limit: 1000 })
  initCharts()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  dailyChart.value?.dispose()
  behaviorChart.value?.dispose()
})
</script>

<style scoped>
.history-page {
  min-height: 100%;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-header h1 {
  font-size: 24px;
  color: #1f2937;
  margin: 0;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.filter-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  margin-bottom: 20px;
}

.filter-card :deep(.el-form-item) {
  margin-bottom: 0;
}

.chart-row {
  margin-bottom: 20px;
}

.chart-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.chart-container {
  height: 300px;
  width: 100%;
}

.timeline-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.timeline-container {
  padding: 20px;
}

.day-alerts-card {
  border: 1px solid #e5e7eb;
}

.day-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.date-label {
  font-weight: 600;
  color: #1f2937;
}

.day-alerts-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.alert-item {
  display: flex;
  gap: 16px;
  padding: 16px;
  border-radius: 8px;
  background: #f9fafb;
  cursor: pointer;
  transition: all 0.3s ease;
  border-left: 3px solid #e5e7eb;
}

.alert-item:hover {
  background: #f3f4f6;
  transform: translateX(4px);
}

.alert-item.risk-3 {
  border-left-color: #f56c6c;
  background: #fef2f2;
}

.alert-item.risk-2 {
  border-left-color: #e6a23c;
  background: #fffbeb;
}

.alert-item.risk-1 {
  border-left-color: #409EFF;
  background: #eff6ff;
}

.alert-time {
  font-family: 'Consolas', monospace;
  font-size: 14px;
  color: #6b7280;
  font-weight: 500;
  white-space: nowrap;
}

.alert-content {
  flex: 1;
  min-width: 0;
}

.alert-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.risk-level {
  font-size: 12px;
  color: #6b7280;
}

.alert-summary {
  font-size: 13px;
  color: #374151;
  margin: 0 0 8px;
  line-height: 1.5;
}

.alert-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #6b7280;
}

.alert-location {
  display: flex;
  align-items: center;
  gap: 4px;
}

.risk-text {
  font-weight: 500;
}

.risk-text.risk-3 {
  color: #f56c6c;
}

.risk-text.risk-2 {
  color: #e6a23c;
}

.risk-text.risk-1 {
  color: #409EFF;
}

.table-container {
  padding: 10px 0;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  padding-top: 20px;
  margin-top: 20px;
  border-top: 1px solid #f3f4f6;
}
</style>
