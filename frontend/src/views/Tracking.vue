<template>
  <div class="tracking-page">
    <div class="page-header">
      <h1>人员追踪</h1>
      <div class="header-actions">
        <el-button type="primary" @click="handleSimulateTracking" :loading="trackingStore.loading">
          <el-icon><VideoPlay /></el-icon>
          模拟追踪
        </el-button>
        <el-button @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" label-position="left">
        <el-form-item label="摄像头">
          <el-select v-model="filterForm.camera_id" placeholder="全部摄像头" clearable @change="applyFilters">
            <el-option
              v-for="camera in trackingStore.cameras"
              :key="camera.camera_id"
              :value="camera.camera_id"
              :label="camera.name"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="人员ID">
          <el-input v-model="filterForm.person_id" placeholder="输入人员ID搜索" clearable @change="applyFilters" />
        </el-form-item>

        <el-form-item label="状态">
          <el-select v-model="filterForm.status" placeholder="全部状态" clearable @change="applyFilters">
            <el-option value="active" label="追踪中" />
            <el-option value="completed" label="已完成" />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="applyFilters">
            <el-icon><Search /></el-icon>
            筛选
          </el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-row :gutter="20" class="stats-row">
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #667eea;">{{ trackingStore.statistics?.total_cameras || trackingStore.cameras.length || 0 }}</span>
            <span class="mini-stat-label">摄像头总数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #f56c6c;">{{ trackingStore.statistics?.active_tracking || trackingStore.tracks.filter(t => t.status === 'active').length || 0 }}</span>
            <span class="mini-stat-label">追踪中人数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #e6a23c;">{{ trackingStore.statistics?.today_tracks || 0 }}</span>
            <span class="mini-stat-label">今日轨迹数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #409EFF;">{{ trackingStore.statistics?.cross_camera_count || 0 }}</span>
            <span class="mini-stat-label">跨摄像头追踪次数</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="section-card">
      <template #header>
        <div class="card-header">
          <span class="card-title">摄像头列表</span>
        </div>
      </template>
      <el-row :gutter="20">
        <el-col :xs="12" :sm="8" :md="4" v-for="camera in trackingStore.cameras.slice(0, 6)" :key="camera.camera_id">
          <div class="camera-card" :class="{ offline: !camera.is_active }">
            <div class="camera-icon">
              <el-icon :size="28" :color="camera.is_active ? '#67c23a' : '#909399'">
                <VideoCamera />
              </el-icon>
            </div>
            <div class="camera-name">{{ camera.name }}</div>
            <div class="camera-location">
              <el-icon><Location /></el-icon>
              {{ camera.location || '未知位置' }}
            </div>
            <el-tag :type="camera.is_active ? 'success' : 'info'" size="small" class="camera-status">
              {{ camera.is_active ? '在线' : '离线' }}
            </el-tag>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <el-card class="section-card">
      <template #header>
        <div class="card-header">
          <span class="card-title">轨迹列表</span>
        </div>
      </template>
      <el-table
        :data="filteredTracks"
        style="width: 100%"
        v-loading="trackingStore.loading"
        row-key="track_id"
      >
        <el-table-column prop="track_id" label="轨迹ID" width="140">
          <template #default="{ row }">
            <span class="track-id-text">{{ row.track_id }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="person_id" label="人员ID" width="120">
          <template #default="{ row }">
            <el-tag type="primary" size="small">{{ row.person_id }}</el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="current_camera" label="当前摄像头" width="160">
          <template #default="{ row }">
            <span>{{ row.current_camera || '-' }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="point_count" label="位置点数量" width="120">
          <template #default="{ row }">
            <span>{{ row.track_points?.length || row.point_count || 0 }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="start_time" label="开始时间" width="160">
          <template #default="{ row }">
            <span class="time-text">{{ formatTime(row.start_time) }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">
              {{ row.status === 'active' ? '追踪中' : '已完成' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="viewTimeline(row)"
            >
              <el-icon><Timer /></el-icon>
              查看时间线
            </el-button>
            <el-button
              type="warning"
              size="small"
              @click="viewHeatmap(row)"
            >
              <el-icon><Histogram /></el-icon>
              查看热力图
            </el-button>
            <el-button
              v-if="row.status === 'active'"
              type="danger"
              size="small"
              @click="handleEndTrack(row)"
            >
              <el-icon><VideoPause /></el-icon>
              结束追踪
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card v-if="selectedTrack" class="visualization-card">
      <template #header>
        <div class="card-header">
          <span class="card-title">轨迹可视化 - {{ selectedTrack.person_id }}</span>
          <el-button type="text" @click="closeVisualization">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
      </template>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="时间线视图" name="timeline">
          <div v-loading="trackingStore.loading" class="timeline-container">
            <el-empty v-if="trackingStore.trackTimeline.length === 0" description="暂无时间线数据" />
            <el-timeline v-else>
              <el-timeline-item
                v-for="(item, index) in trackingStore.trackTimeline"
                :key="index"
                :timestamp="formatTime(item.timestamp)"
                :type="index === 0 ? 'primary' : index === trackingStore.trackTimeline.length - 1 ? 'success' : 'info'"
                placement="top"
              >
                <el-card shadow="never" class="timeline-card">
                  <div class="timeline-content">
                    <div class="timeline-camera">
                      <el-icon><VideoCamera /></el-icon>
                      <strong>{{ item.camera_name || item.camera_id }}</strong>
                    </div>
                    <div class="timeline-location">
                      <el-icon><Location /></el-icon>
                      {{ item.location || '未知位置' }}
                    </div>
                    <div class="timeline-info">
                      <el-tag size="small" type="info">
                        置信度: {{ ((item.confidence || 0) * 100).toFixed(1) }}%
                      </el-tag>
                      <span v-if="item.is_cross_camera" class="cross-camera-badge">
                        <el-icon><Switch /></el-icon>
                        跨摄像头
                      </span>
                    </div>
                  </div>
                </el-card>
              </el-timeline-item>
            </el-timeline>
          </div>
        </el-tab-pane>

        <el-tab-pane label="热力图视图" name="heatmap">
          <div v-loading="trackingStore.loading" class="heatmap-container">
            <el-empty v-if="trackingStore.trackHeatmap.length === 0" description="暂无热力图数据" />
            <div v-else ref="heatmapChartRef" class="heatmap-chart"></div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useTrackingStore } from '@/stores/tracking'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Refresh,
  Search,
  VideoCamera,
  Location,
  Timer,
  Histogram,
  VideoPause,
  VideoPlay,
  Switch,
  Close
} from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import dayjs from 'dayjs'

const trackingStore = useTrackingStore()

const filterForm = ref({
  camera_id: null,
  person_id: '',
  status: null
})

const selectedTrack = ref(null)
const activeTab = ref('timeline')
const heatmapChartRef = ref(null)
let heatmapChart = null

const filteredTracks = computed(() => {
  let tracks = trackingStore.tracks

  if (filterForm.value.camera_id) {
    tracks = tracks.filter(t => t.current_camera_id === filterForm.value.camera_id ||
      t.track_points?.some(p => p.camera_id === filterForm.value.camera_id))
  }

  if (filterForm.value.person_id) {
    const searchId = filterForm.value.person_id.toLowerCase()
    tracks = tracks.filter(t => t.person_id?.toLowerCase().includes(searchId))
  }

  if (filterForm.value.status) {
    tracks = tracks.filter(t => t.status === filterForm.value.status)
  }

  return tracks
})

function formatTime(timestamp) {
  return dayjs(timestamp).format('YYYY-MM-DD HH:mm:ss')
}

function applyFilters() {
  trackingStore.fetchTracks(filterForm.value)
}

function resetFilters() {
  filterForm.value = {
    camera_id: null,
    person_id: '',
    status: null
  }
  trackingStore.fetchTracks()
}

function refreshData() {
  trackingStore.fetchCameras()
  trackingStore.fetchTracks()
  trackingStore.fetchStatistics()
  ElMessage.success('已刷新')
}

async function handleSimulateTracking() {
  try {
    const results = await trackingStore.simulateTracking()
    ElMessage.success(`模拟追踪完成，生成 ${results?.length || 0} 条追踪记录`)
    await trackingStore.fetchStatistics()
  } catch (error) {
    ElMessage.error('模拟追踪失败')
  }
}

async function viewTimeline(track) {
  selectedTrack.value = track
  activeTab.value = 'timeline'
  try {
    await trackingStore.fetchTrackTimeline(track.track_id)
  } catch (error) {
    ElMessage.error('获取时间线数据失败')
  }
}

async function viewHeatmap(track) {
  selectedTrack.value = track
  activeTab.value = 'heatmap'
  try {
    await trackingStore.fetchTrackHeatmap(track.track_id)
    nextTick(() => {
      initHeatmapChart()
    })
  } catch (error) {
    ElMessage.error('获取热力图数据失败')
  }
}

async function handleEndTrack(track) {
  try {
    await ElMessageBox.confirm(
      `确认结束该人员的追踪？\n人员ID：${track.person_id}`,
      '确认结束追踪',
      {
        confirmButtonText: '确认',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await trackingStore.endTrack(track.track_id)
    ElMessage.success('追踪已结束')
    await trackingStore.fetchStatistics()

    if (selectedTrack.value?.track_id === track.track_id) {
      selectedTrack.value.status = 'completed'
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('操作失败')
    }
  }
}

function closeVisualization() {
  selectedTrack.value = null
  trackingStore.clearCurrentTrack()
  if (heatmapChart) {
    heatmapChart.dispose()
    heatmapChart = null
  }
}

function initHeatmapChart() {
  if (!heatmapChartRef.value) return
  if (heatmapChart) heatmapChart.dispose()

  heatmapChart = echarts.init(heatmapChartRef.value)

  const heatmapData = trackingStore.trackHeatmap
  const xData = []
  const yData = []
  const data = []

  const xLabels = [...new Set(heatmapData.map(d => d.x_label || d.camera_id || d.location))]
  const yLabels = [...new Set(heatmapData.map(d => {
    const hour = dayjs(d.timestamp).format('HH')
    return `${hour}:00`
  }))].sort()

  xLabels.forEach((x, xIdx) => {
    xData.push(x)
    yLabels.forEach((y, yIdx) => {
      const item = heatmapData.find(d =>
        (d.x_label || d.camera_id || d.location) === x &&
        dayjs(d.timestamp).format('HH') === y.split(':')[0]
      )
      if (item) {
        data.push([xIdx, yIdx, item.count || item.value || item.weight || 1])
      }
    })
  })

  yData.push(...yLabels)

  const option = {
    tooltip: {
      position: 'top',
      formatter: function(params) {
        return `${xData[params.data[0]]}<br/>${yData[params.data[1]]}<br/>出现次数: ${params.data[2]}`
      }
    },
    grid: {
      left: '10%',
      right: '10%',
      top: '10%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: xData,
      splitArea: {
        show: true
      },
      axisLabel: {
        rotate: 45,
        fontSize: 11
      }
    },
    yAxis: {
      type: 'category',
      data: yData,
      splitArea: {
        show: true
      },
      axisLabel: {
        fontSize: 11
      }
    },
    visualMap: {
      min: 0,
      max: Math.max(...data.map(d => d[2]), 1),
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: '0%',
      inRange: {
        color: ['#e0f7fa', '#80deea', '#26c6da', '#00acc1', '#00838f']
      }
    },
    series: [{
      name: '轨迹热力图',
      type: 'heatmap',
      data: data,
      label: {
        show: true,
        fontSize: 10
      },
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowColor: 'rgba(0, 0, 0, 0.5)'
        }
      }
    }]
  }

  if (xData.length === 0 || yData.length === 0) {
    const simpleData = heatmapData.map((d, i) => [
      d.longitude || i * 10,
      d.latitude || Math.random() * 100,
      d.count || d.value || d.weight || 1
    ])

    option.xAxis = {
      type: 'value',
      name: 'X坐标'
    }
    option.yAxis = {
      type: 'value',
      name: 'Y坐标'
    }
    option.series = [{
      name: '轨迹热力图',
      type: 'scatter',
      data: simpleData,
      symbolSize: function(val) {
        return Math.max(val[2] * 5, 15)
      },
      itemStyle: {
        color: new echarts.graphic.RadialGradient(0.4, 0.3, 1, [
          { offset: 0, color: 'rgb(129, 140, 248)' },
          { offset: 1, color: 'rgb(99, 102, 241)' }
        ])
      }
    }]
    delete option.visualMap
  }

  heatmapChart.setOption(option)
}

const handleResize = () => {
  heatmapChart?.resize()
}

onMounted(() => {
  trackingStore.fetchCameras()
  trackingStore.fetchTracks()
  trackingStore.fetchStatistics()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  if (heatmapChart) {
    heatmapChart.dispose()
  }
})
</script>

<style scoped>
.tracking-page {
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

.section-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-weight: 600;
  font-size: 16px;
  color: #1f2937;
}

.camera-card {
  background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
  border-radius: 12px;
  padding: 20px;
  text-align: center;
  transition: all 0.3s ease;
  border: 1px solid #bae6fd;
  margin-bottom: 16px;
}

.camera-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(56, 189, 248, 0.2);
}

.camera-card.offline {
  background: linear-gradient(135deg, #f9fafb 0%, #f3f4f6 100%);
  border-color: #e5e7eb;
}

.camera-card.offline:hover {
  box-shadow: 0 8px 24px rgba(156, 163, 175, 0.2);
}

.camera-icon {
  margin-bottom: 12px;
}

.camera-name {
  font-weight: 600;
  font-size: 14px;
  color: #1f2937;
  margin-bottom: 8px;
}

.camera-location {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  font-size: 12px;
  color: #6b7280;
  margin-bottom: 12px;
}

.camera-status {
  display: inline-block;
}

.track-id-text {
  font-family: 'Consolas', monospace;
  font-size: 13px;
  color: #374151;
}

.time-text {
  color: #6b7280;
  font-size: 13px;
  font-family: 'Consolas', monospace;
}

.visualization-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.timeline-container {
  padding: 20px;
  max-height: 500px;
  overflow-y: auto;
}

.timeline-card {
  padding: 0;
  border: 1px solid #f3f4f6;
  border-radius: 8px;
}

.timeline-content {
  padding: 12px 16px;
}

.timeline-camera {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: #1f2937;
  margin-bottom: 6px;
}

.timeline-location {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #6b7280;
  margin-bottom: 8px;
}

.timeline-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.cross-camera-badge {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px 8px;
  background: #fef3c7;
  color: #d97706;
  border-radius: 4px;
  font-size: 11px;
}

.heatmap-container {
  padding: 20px;
}

.heatmap-chart {
  height: 400px;
  width: 100%;
}
</style>
