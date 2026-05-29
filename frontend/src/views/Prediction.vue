<template>
  <div class="prediction-page">
    <div class="page-header">
      <h1>时序预测</h1>
      <div class="header-actions">
        <el-button type="primary" @click="handleGeneratePrediction" :loading="predictionStore.loading">
          <el-icon><Promotion /></el-icon>
          生成预测
        </el-button>
        <el-button @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
        <el-button type="danger" @click="handleViewHighRisk" :loading="predictionStore.loading">
          <el-icon><Warning /></el-icon>
          查看高风险
        </el-button>
      </div>
    </div>

    <el-card class="filter-card">
      <el-form :inline="true" :model="predictionForm" label-position="left">
        <el-form-item label="位置选择">
          <el-select v-model="predictionForm.location" placeholder="请选择位置" clearable>
            <el-option v-for="loc in locations" :key="loc" :label="loc" :value="loc" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="预测时长">
          <el-input-number v-model="predictionForm.hours_ahead" :min="1" :max="168" :step="1" />
          <span class="form-unit">小时</span>
        </el-form-item>
        
        <el-form-item label="模型类型">
          <el-select v-model="predictionForm.model_type" placeholder="请选择模型">
            <el-option label="ARIMA 时序模型" value="arima" />
            <el-option label="LSTM 深度学习" value="lstm" />
            <el-option label="Prophet 预测模型" value="prophet" />
          </el-select>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="handleGeneratePrediction" :loading="predictionStore.loading">
            生成预测
          </el-button>
          <el-button @click="resetForm">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-row :gutter="20" class="stats-row">
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #409EFF;">{{ predictionStore.statistics?.today_count || 0 }}</span>
            <span class="mini-stat-label">今日预测次数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #f56c6c;">{{ predictionStore.statistics?.high_risk_count || 0 }}</span>
            <span class="mini-stat-label">高风险预警数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #e6a23c;">{{ predictionStore.statistics?.medium_risk_count || 0 }}</span>
            <span class="mini-stat-label">中风险预警数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #67c23a;">{{ predictionStore.statistics?.low_risk_count || 0 }}</span>
            <span class="mini-stat-label">低风险预警数</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="chart-card">
      <template #header>
        <span>未来24小时风险趋势</span>
      </template>
      <div ref="trendChartRef" class="chart-container" v-loading="predictionStore.loading"></div>
    </el-card>

    <el-card class="result-card" v-if="predictionStore.predictionResult">
      <template #header>
        <span>最新预测结果</span>
      </template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="预测ID">
          {{ predictionStore.predictionResult.prediction_id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="风险等级">
          <el-tag :type="riskTagType(predictionStore.predictionResult.predicted_risk_level)" size="large">
            {{ riskLevelText(predictionStore.predictionResult.predicted_risk_level) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="风险分数">
          <span class="risk-score" :class="`risk-${predictionStore.predictionResult.predicted_risk_level}`">
            {{ ((predictionStore.predictionResult.risk_score || 0) * 100).toFixed(1) }}%
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="预测时间">
          {{ formatTime(predictionStore.predictionResult.timestamp) }}
        </el-descriptions-item>
        <el-descriptions-item label="位置" :span="2">
          <span class="location-text">
            <el-icon><Location /></el-icon>
            {{ predictionStore.predictionResult.location || '未知' }}
          </span>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card class="history-card">
      <template #header>
        <div class="card-header">
          <span>预测历史</span>
          <div class="filter-bar">
            <el-select v-model="historyFilter.risk_level" placeholder="按风险等级筛选" clearable @change="applyHistoryFilter" size="small">
              <el-option :value="3" label="高风险" />
              <el-option :value="2" label="中风险" />
              <el-option :value="1" label="低风险" />
            </el-select>
          </div>
        </div>
      </template>
      <el-table
        :data="filteredHistory"
        style="width: 100%"
        v-loading="predictionStore.loading"
        row-key="prediction_id"
      >
        <el-table-column prop="prediction_id" label="预测ID" width="180" />
        
        <el-table-column prop="location" label="位置" width="140">
          <template #default="{ row }">
            <span class="location-text">
              <el-icon><Location /></el-icon>
              {{ row.location || '未知' }}
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="predicted_risk_level" label="风险等级" width="120">
          <template #default="{ row }">
            <div class="risk-level-cell">
              <div class="risk-dot" :class="`risk-${row.predicted_risk_level}`"></div>
              <span :class="`risk-text risk-${row.predicted_risk_level}`">
                {{ riskLevelText(row.predicted_risk_level) }}
              </span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="risk_score" label="风险分数" width="120">
          <template #default="{ row }">
            <span class="risk-score" :class="`risk-${row.predicted_risk_level}`">
              {{ ((row.risk_score || 0) * 100).toFixed(1) }}%
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="timestamp" label="预测时间" width="180">
          <template #default="{ row }">
            <span class="time-text">{{ formatTime(row.timestamp) }}</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'completed' ? 'success' : 'info'" size="small">
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="filteredHistory.length"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { usePredictionStore } from '@/stores/prediction'
import { ElMessage } from 'element-plus'
import { Promotion, Refresh, Warning, Location } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import dayjs from 'dayjs'

const predictionStore = usePredictionStore()

const locations = ['教学楼入口', '操场', '宿舍楼下', '图书馆门口', '食堂门口', '实验楼走廊']

const predictionForm = ref({
  location: null,
  hours_ahead: 24,
  model_type: 'arima'
})

const historyFilter = ref({
  risk_level: null
})

const currentPage = ref(1)
const pageSize = ref(10)
const trendChartRef = ref(null)
let trendChart = null

const filteredHistory = computed(() => {
  let predictions = predictionStore.predictions
  
  if (historyFilter.value.risk_level !== null) {
    predictions = predictions.filter(p => p.predicted_risk_level === historyFilter.value.risk_level)
  }
  
  return predictions
})

function riskTagType(level) {
  const types = { 1: 'info', 2: 'warning', 3: 'danger' }
  return types[level] || 'info'
}

function riskLevelText(level) {
  const map = { 1: '低风险', 2: '中风险', 3: '高风险' }
  return map[level] || '未知'
}

function statusText(status) {
  const map = { 'completed': '已完成', 'pending': '处理中', 'failed': '失败' }
  return map[status] || status
}

function formatTime(timestamp) {
  if (!timestamp) return '-'
  return dayjs(timestamp).format('YYYY-MM-DD HH:mm:ss')
}

async function handleGeneratePrediction() {
  try {
    await predictionStore.generatePrediction(predictionForm.value)
    ElMessage.success('预测生成成功')
    nextTick(() => initTrendChart())
    await predictionStore.fetchStatistics()
  } catch (error) {
    ElMessage.error('预测生成失败')
  }
}

async function handleViewHighRisk() {
  try {
    await predictionStore.fetchHighRisk(24)
    if (predictionStore.highRiskPredictions.length > 0) {
      ElMessage.info(`发现 ${predictionStore.highRiskPredictions.length} 个高风险预测`)
    } else {
      ElMessage.success('未发现高风险预测')
    }
  } catch (error) {
    ElMessage.error('获取高风险预测失败')
  }
}

async function refreshData() {
  try {
    await Promise.all([
      predictionStore.fetchHistory({ limit: 100 }),
      predictionStore.fetchStatistics()
    ])
    ElMessage.success('已刷新')
    nextTick(() => initTrendChart())
  } catch (error) {
    ElMessage.error('刷新失败')
  }
}

function resetForm() {
  predictionForm.value = {
    location: null,
    hours_ahead: 24,
    model_type: 'arima'
  }
}

function applyHistoryFilter() {
  currentPage.value = 1
}

function handleSizeChange(val) {
  pageSize.value = val
}

function handleCurrentChange(val) {
  currentPage.value = val
}

function initTrendChart() {
  if (!trendChartRef.value) return
  
  if (trendChart) {
    trendChart.dispose()
  }
  
  trendChart = echarts.init(trendChartRef.value)
  
  const predictions = predictionStore.predictions
  let timeSeriesData = []
  
  if (predictions.length > 0 && predictions[0].time_series_data) {
    timeSeriesData = predictions[0].time_series_data
  } else {
    const now = dayjs()
    for (let i = 0; i < 24; i++) {
      timeSeriesData.push({
        hour: i,
        risk_score: 0.3 + Math.random() * 0.4,
        timestamp: now.add(i, 'hour').format('YYYY-MM-DD HH:mm:ss')
      })
    }
  }
  
  const xData = timeSeriesData.map(d => {
    if (d.timestamp) {
      return dayjs(d.timestamp).format('MM-DD HH:mm')
    }
    return `+${d.hour}h`
  })
  
  const yData = timeSeriesData.map(d => ((d.risk_score || 0) * 100).toFixed(1))
  
  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: '{b}<br/>风险分数: {c}%'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: xData,
      axisLabel: {
        color: '#6b7280',
        fontSize: 11,
        rotate: 30
      },
      axisLine: {
        lineStyle: {
          color: '#e5e7eb'
        }
      }
    },
    yAxis: {
      type: 'value',
      max: 100,
      axisLabel: {
        formatter: '{value}%',
        color: '#6b7280'
      },
      splitLine: {
        lineStyle: {
          color: '#f3f4f6'
        }
      }
    },
    visualMap: {
      show: false,
      pieces: [
        { lte: 30, color: '#67c23a' },
        { gt: 30, lte: 60, color: '#e6a23c' },
        { gt: 60, color: '#f56c6c' }
      ]
    },
    series: [{
      type: 'line',
      data: yData,
      smooth: true,
      symbol: 'circle',
      symbolSize: 6,
      lineStyle: {
        width: 3
      },
      areaStyle: {
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ]
        }
      },
      markLine: {
        data: [
          { yAxis: 70, name: '高风险线', lineStyle: { color: '#f56c6c', type: 'dashed', width: 2 } },
          { yAxis: 40, name: '中风险线', lineStyle: { color: '#e6a23c', type: 'dashed', width: 2 } }
        ],
        label: {
          formatter: '{b}: {c}%'
        }
      }
    }]
  }
  
  trendChart.setOption(option)
}

const handleResize = () => {
  if (trendChart) {
    trendChart.resize()
  }
}

watch(
  () => predictionStore.predictions,
  () => {
    nextTick(() => initTrendChart())
  },
  { deep: true }
)

onMounted(() => {
  predictionStore.fetchHistory({ limit: 100 })
  predictionStore.fetchStatistics()
  window.addEventListener('resize', handleResize)
  nextTick(() => initTrendChart())
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  if (trendChart) {
    trendChart.dispose()
  }
})
</script>

<style scoped>
.prediction-page {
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

.form-unit {
  margin-left: 4px;
  color: #6b7280;
  font-size: 13px;
}

.stats-row {
  margin-bottom: 20px;
}

.mini-stat-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.mini-stat-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px 0;
}

.mini-stat-value {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
}

.mini-stat-label {
  font-size: 13px;
  color: #6b7280;
  margin-top: 4px;
}

.chart-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  margin-bottom: 20px;
}

.chart-container {
  height: 350px;
  width: 100%;
}

.result-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  margin-bottom: 20px;
}

.history-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.filter-bar {
  display: flex;
  gap: 8px;
}

.location-text {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #6b7280;
  font-size: 13px;
}

.time-text {
  color: #6b7280;
  font-size: 13px;
  font-family: 'Consolas', monospace;
}

.risk-level-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.risk-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.risk-dot.risk-3 {
  background: #f56c6c;
  box-shadow: 0 0 8px rgba(245, 108, 108, 0.5);
}

.risk-dot.risk-2 {
  background: #e6a23c;
  box-shadow: 0 0 8px rgba(230, 162, 60, 0.5);
}

.risk-dot.risk-1 {
  background: #67c23a;
  box-shadow: 0 0 8px rgba(103, 194, 58, 0.5);
}

.risk-text {
  font-weight: 500;
  font-size: 13px;
}

.risk-text.risk-3 {
  color: #f56c6c;
}

.risk-text.risk-2 {
  color: #e6a23c;
}

.risk-text.risk-1 {
  color: #67c23a;
}

.risk-score {
  font-weight: 600;
  font-size: 14px;
}

.risk-score.risk-3 {
  color: #f56c6c;
}

.risk-score.risk-2 {
  color: #e6a23c;
}

.risk-score.risk-1 {
  color: #67c23a;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  padding-top: 20px;
  border-top: 1px solid #f3f4f6;
  margin-top: 20px;
}
</style>
