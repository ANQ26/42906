<template>
  <div class="dashboard">
    <div class="page-header">
      <h1>数据概览</h1>
      <p class="subtitle">校园异常行为智能分析系统运行状态</p>
    </div>
    
    <el-row :gutter="20" class="stats-cards">
      <el-col :xs="12" :sm="12" :md="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
              <el-icon :size="28"><Warning /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics?.total_alerts || 0 }}</div>
              <div class="stat-label">今日告警</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :xs="12" :sm="12" :md="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
              <el-icon :size="28"><Bell /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value high-risk">{{ statistics?.high_risk || 0 }}</div>
              <div class="stat-label">高风险</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :xs="12" :sm="12" :md="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
              <el-icon :size="28"><Monitor /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ websocketStore.isDetecting ? '运行中' : '待机' }}</div>
              <div class="stat-label">检测状态</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :xs="12" :sm="12" :md="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);">
              <el-icon :size="28"><Connection /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value" :class="websocketStore.isConnected ? 'connected' : 'disconnected'">
                {{ websocketStore.isConnected ? '已连接' : '未连接' }}
              </div>
              <div class="stat-label">服务状态</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" class="charts-row">
      <el-col :xs="24" :md="16">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span>24小时告警趋势</span>
              <el-radio-group v-model="chartDays" size="small">
                <el-radio-button :value="1">今日</el-radio-button>
                <el-radio-button :value="7">本周</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="trendChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      
      <el-col :xs="24" :md="8">
        <el-card class="chart-card">
          <template #header>
            <span>告警类型分布</span>
          </template>
          <div ref="pieChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" class="bottom-row">
      <el-col :xs="24" :md="12">
        <el-card class="recent-alerts-card">
          <template #header>
            <div class="card-header">
              <span>最新告警</span>
              <router-link to="/alerts">查看全部</router-link>
            </div>
          </template>
          <el-table :data="recentAlerts" style="width: 100%" v-loading="loading">
            <el-table-column prop="behavior_name" label="异常行为" width="120">
              <template #default="{ row }">
                <el-tag :type="riskTagType(row.risk_level)" size="small">
                  {{ row.behavior_name }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="location" label="位置" width="100">
              <template #default="{ row }">
                <span class="location-text">{{ row.location || '未知' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="risk_level" label="风险等级" width="80">
              <template #default="{ row }">
                <span :class="`risk-text risk-${row.risk_level}`">
                  {{ riskLevelText(row.risk_level) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="timestamp" label="时间" width="140">
              <template #default="{ row }">
                {{ formatTime(row.timestamp) }}
              </template>
            </el-table-column>
            <el-table-column prop="is_acknowledged" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_acknowledged ? 'success' : 'danger'" size="small">
                  {{ row.is_acknowledged ? '已处理' : '待处理' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <el-col :xs="24" :md="12">
        <el-card class="quick-actions-card">
          <template #header>
            <span>快捷操作</span>
          </template>
          <div class="quick-actions">
            <router-link to="/monitor" class="action-item">
              <div class="action-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
                <el-icon :size="32"><VideoCamera /></el-icon>
              </div>
              <span class="action-label">实时监控</span>
            </router-link>

            <router-link to="/tracking" class="action-item">
              <div class="action-icon" style="background: linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%);">
                <el-icon :size="32"><Position /></el-icon>
              </div>
              <span class="action-label">人员追踪</span>
            </router-link>

            <router-link to="/prediction" class="action-item">
              <div class="action-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                <el-icon :size="32"><TrendCharts /></el-icon>
              </div>
              <span class="action-label">风险预测</span>
            </router-link>

            <router-link to="/emergency" class="action-item">
              <div class="action-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
                <el-icon :size="32"><AlarmClock /></el-icon>
              </div>
              <span class="action-label">应急联动</span>
            </router-link>

            <router-link to="/rules" class="action-item">
              <div class="action-icon" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);">
                <el-icon :size="32"><Setting /></el-icon>
              </div>
              <span class="action-label">规则配置</span>
            </router-link>

            <router-link to="/push" class="action-item">
              <div class="action-icon" style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);">
                <el-icon :size="32"><ChatDotRound /></el-icon>
              </div>
              <span class="action-label">移动推送</span>
            </router-link>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useAlertStore } from '@/stores/alert'
import { useWebSocketStore } from '@/stores/websocket'
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import { ElMessage } from 'element-plus'

const router = useRouter()
const alertStore = useAlertStore()
const websocketStore = useWebSocketStore()

const trendChartRef = ref(null)
const pieChartRef = ref(null)
const trendChart = ref(null)
const pieChart = ref(null)
const chartDays = ref(7)
const loading = computed(() => alertStore.loading)

const statistics = computed(() => alertStore.statistics)

const recentAlerts = computed(() => {
  return alertStore.alerts.slice(0, 10)
})

function riskTagType(level) {
  const types = { 1: 'info', 2: 'warning', 3: 'danger' }
  return types[level] || 'info'
}

function riskLevelText(level) {
  const map = { 1: '低风险', 2: '中风险', 3: '高风险' }
  return map[level] || '未知'
}

function formatTime(timestamp) {
  return dayjs(timestamp).format('MM-DD HH:mm:ss')
}

function toggleDetection() {
  if (!websocketStore.isConnected) {
    websocketStore.connect()
    ElMessage.info('正在连接服务器...')
    return
  }
  
  if (websocketStore.isDetecting) {
    websocketStore.stopDetection()
    ElMessage.info('已停止检测')
  } else {
    websocketStore.startDetection()
    ElMessage.success('已开始检测')
  }
}

function initTrendChart() {
  if (!trendChartRef.value) return
  
  if (trendChart.value) {
    trendChart.value.dispose()
  }
  
  trendChart.value = echarts.init(trendChartRef.value)
  
  const hours = Array.from({ length: 24 }, (_, i) => `${i}:00`)
  const byHour = statistics.value?.by_hour || {}
  
  const data = hours.map(hour => {
    const h = parseInt(hour)
    return byHour[h] || 0
  })
  
  const option = {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e5e7eb',
      textStyle: { color: '#374151' }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: hours,
      axisLine: { lineStyle: { color: '#e5e7eb' } },
      axisLabel: { color: '#6b7280', fontSize: 11 }
    },
    yAxis: {
      type: 'value',
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: '#f3f4f6' } },
      axisLabel: { color: '#6b7280' }
    },
    series: [{
      name: '告警数量',
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 6,
      lineStyle: {
        color: '#667eea',
        width: 3
      },
      itemStyle: {
        color: '#667eea',
        borderColor: '#fff',
        borderWidth: 2
      },
      areaStyle: {
        color: {
          type: 'linear',
          x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(102, 126, 234, 0.3)' },
            { offset: 1, color: 'rgba(102, 126, 234, 0.05)' }
          ]
        }
      },
      data: data
    }]
  }
  
  trendChart.value.setOption(option)
}

function initPieChart() {
  if (!pieChartRef.value) return
  
  if (pieChart.value) {
    pieChart.value.dispose()
  }
  
  pieChart.value = echarts.init(pieChartRef.value)
  
  const byType = statistics.value?.by_behavior_type || {}
  const data = Object.entries(byType).map(([name, value]) => ({ name, value }))
  
  const colors = ['#667eea', '#f093fb', '#4facfe', '#43e97b', '#fa709a', '#fee140']
  
  const option = {
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e5e7eb',
      textStyle: { color: '#374151' }
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center',
      itemWidth: 10,
      itemHeight: 10,
      textStyle: { color: '#6b7280', fontSize: 11 }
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
      label: {
        show: false
      },
      emphasis: {
        label: {
          show: true,
          fontSize: 13,
          fontWeight: 'bold'
        }
      },
      labelLine: {
        show: false
      },
      data: data.length ? data : [{ name: '暂无数据', value: 1 }]
    }]
  }
  
  pieChart.value.setOption(option)
}

function initCharts() {
  nextTick(() => {
    initTrendChart()
    initPieChart()
  })
}

watch(
  () => statistics.value,
  () => {
    initCharts()
  },
  { deep: true }
)

watch(chartDays, () => {
  alertStore.fetchStatistics(chartDays.value)
})

const handleResize = () => {
  trendChart.value?.resize()
  pieChart.value?.resize()
}

onMounted(() => {
  alertStore.fetchAlerts({ limit: 20 })
  alertStore.fetchStatistics(chartDays.value)
  initCharts()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  trendChart.value?.dispose()
  pieChart.value?.dispose()
})
</script>

<style scoped>
.dashboard {
  min-height: 100%;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h1 {
  font-size: 24px;
  color: #1f2937;
  margin: 0 0 4px;
}

.subtitle {
  color: #6b7280;
  font-size: 14px;
  margin: 0;
}

.stats-cards {
  margin-bottom: 20px;
}

.stat-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.stat-content {
  display: flex;
  align-items: center;
  padding: 8px 0;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  margin-right: 16px;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #1f2937;
  line-height: 1.2;
}

.stat-value.high-risk {
  color: #f56c6c;
}

.stat-value.connected {
  color: #67c23a;
}

.stat-value.disconnected {
  color: #909399;
}

.stat-label {
  font-size: 13px;
  color: #6b7280;
  margin-top: 4px;
}

.charts-row {
  margin-bottom: 20px;
}

.chart-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  height: 350px;
}

.chart-container {
  height: 280px;
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header a {
  color: #409EFF;
  font-size: 13px;
}

.bottom-row {
  margin-bottom: 20px;
}

.recent-alerts-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.location-text {
  color: #6b7280;
  font-size: 13px;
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

.quick-actions-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.quick-actions {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.action-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s ease;
  background: #f9fafb;
  text-decoration: none;
}

.action-item:hover {
  background: #f3f4f6;
  transform: translateY(-2px);
}

.action-icon {
  width: 64px;
  height: 64px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  margin-bottom: 12px;
}

.action-label {
  font-size: 14px;
  font-weight: 500;
  color: #374151;
}
</style>
