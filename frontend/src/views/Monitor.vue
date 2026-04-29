<template>
  <div class="monitor-page">
    <div class="page-header">
      <h1>实时监控</h1>
      <div class="header-actions">
        <el-tag :type="connectionStatusType" size="large">
          <el-icon class="status-icon">
            <component :is="websocketStore.isConnected ? 'CircleCheck' : 'CircleClose'" />
          </el-icon>
          {{ websocketStore.isConnected ? '服务已连接' : '服务未连接' }}
        </el-tag>
        
        <el-button
          :type="websocketStore.isDetecting ? 'danger' : 'primary'"
          :loading="!websocketStore.isConnected"
          :icon="websocketStore.isDetecting ? 'Pause' : 'VideoPlay'"
          size="large"
          @click="toggleDetection"
        >
          {{ websocketStore.isDetecting ? '停止检测' : '开始检测' }}
        </el-button>
      </div>
    </div>
    
    <el-row :gutter="20">
      <el-col :xs="24" :lg="18">
        <el-card class="monitor-card">
          <template #header>
            <div class="card-header">
              <div class="camera-info">
                <el-icon><VideoCamera /></el-icon>
                <span class="camera-name">主监控摄像头</span>
                <el-tag v-if="websocketStore.isDetecting" type="danger" effect="dark">
                  <span class="recording-dot"></span>
                  检测中
                </el-tag>
              </div>
              <div class="camera-meta">
                <span class="fps-info">
                  <el-icon><Timer /></el-icon>
                  {{ frameRate }} FPS
                </span>
                <span class="resolution-info">1920×1080</span>
              </div>
            </div>
          </template>
          
          <div class="video-container">
            <div class="video-placeholder">
              <el-icon class="placeholder-icon"><Monitor /></el-icon>
              <p v-if="!websocketStore.isConnected">点击"开始检测"启动实时监控</p>
              <p v-else-if="!websocketStore.isDetecting">检测已暂停</p>
              <p v-else>实时监控画面模拟</p>
            </div>
            
            <div 
              v-if="latestDetection && latestDetection.persons"
              class="detection-overlay"
            >
              <div
                v-for="person in latestDetection.persons"
                :key="person.person_id"
                class="person-bounding-box"
                :style="getBoundingBoxStyle(person.box)"
              >
                <div class="person-label">
                  {{ person.action || 'person' }}
                  <span class="confidence">{{ (person.box.confidence * 100).toFixed(0) }}%</span>
                </div>
              </div>
            </div>
            
            <div class="timestamp-overlay">
              {{ currentTime }}
            </div>
          </div>
        </el-card>
        
        <el-card class="detection-info-card" v-if="latestDetection">
          <template #header>
            <span>当前帧检测信息</span>
          </template>
          <el-descriptions :column="4" border size="small">
            <el-descriptions-item label="帧ID">{{ latestDetection.frame_id }}</el-descriptions-item>
            <el-descriptions-item label="检测人数">{{ latestDetection.persons?.length || 0 }}</el-descriptions-item>
            <el-descriptions-item label="异常行为">{{ latestDetection.abnormal_behaviors?.length || 0 }}</el-descriptions-item>
            <el-descriptions-item label="检测时间">
              {{ formatTime(latestDetection.timestamp) }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      
      <el-col :xs="24" :lg="6">
        <el-card class="sidebar-card">
          <template #header>
            <div class="sidebar-header">
              <span>检测状态</span>
              <el-badge :value="alertStore.unacknowledgedCount" :max="99" />
            </div>
          </template>
          
          <div class="status-overview">
            <div class="status-item">
              <span class="status-label">检测状态</span>
              <el-tag :type="websocketStore.isDetecting ? 'success' : 'info'" size="small">
                {{ websocketStore.isDetecting ? '运行中' : '已停止' }}
              </el-tag>
            </div>
            <div class="status-item">
              <span class="status-label">检测到人数</span>
              <span class="status-value">{{ latestDetection?.persons?.length || 0 }}</span>
            </div>
            <div class="status-item">
              <span class="status-label">异常行为</span>
              <span 
                class="status-value"
                :class="{ 'has-abnormal': latestDetection?.has_abnormal }"
              >
                {{ latestDetection?.abnormal_behaviors?.length || 0 }}
              </span>
            </div>
          </div>
        </el-card>
        
        <el-card class="sidebar-card recent-abnormal-card">
          <template #header>
            <span>最近异常行为</span>
          </template>
          
          <div class="abnormal-list">
            <div
              v-if="!alerts.length"
              class="empty-state"
            >
              <el-icon><CircleCheck /></el-icon>
              <p>暂无异常行为</p>
            </div>
            
            <div
              v-for="alert in alerts.slice(0, 5)"
              :key="alert.alert_id"
              class="abnormal-item"
              :class="`risk-${alert.risk_level}`"
            >
              <div class="abnormal-icon">
                <el-icon v-if="alert.risk_level === 3" color="#f56c6c"><Warning /></el-icon>
                <el-icon v-else-if="alert.risk_level === 2" color="#e6a23c"><WarningFilled /></el-icon>
                <el-icon v-else color="#409EFF"><InfoFilled /></el-icon>
              </div>
              <div class="abnormal-info">
                <div class="abnormal-name">
                  {{ alert.behavior_name }}
                  <el-tag :type="riskTagType(alert.risk_level)" size="small" effect="dark">
                    {{ riskLevelText(alert.risk_level) }}
                  </el-tag>
                </div>
                <div class="abnormal-meta">
                  <span class="abnormal-time">{{ formatTime(alert.timestamp) }}</span>
                  <span v-if="alert.location" class="abnormal-location">
                    <el-icon><Location /></el-icon>
                    {{ alert.location }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </el-card>
        
        <el-card class="sidebar-card">
          <template #header>
            <span>行为类型说明</span>
          </template>
          
          <div class="behavior-types">
            <div class="behavior-type-item" v-for="behavior in behaviorTypes" :key="behavior.id">
              <div 
                class="behavior-indicator"
                :class="`risk-${behavior.risk_level}`"
              ></div>
              <div class="behavior-details">
                <span class="behavior-name">{{ behavior.name }}</span>
                <span class="behavior-desc">{{ behavior.description }}</span>
              </div>
              <el-tag :type="riskTagType(behavior.risk_level)" size="small">
                {{ riskLevelText(behavior.risk_level) }}
              </el-tag>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useWebSocketStore } from '@/stores/websocket'
import { useAlertStore } from '@/stores/alert'
import { detectionApi } from '@/utils/api'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'

const websocketStore = useWebSocketStore()
const alertStore = useAlertStore()

const frameRate = ref(0)
const frameCount = ref(0)
const lastUpdateTime = ref(Date.now())
const currentTime = ref('')
const behaviorTypes = ref([])

const latestDetection = computed(() => websocketStore.latestDetection)
const alerts = computed(() => alertStore.alerts)

const connectionStatusType = computed(() => {
  return websocketStore.isConnected ? 'success' : 'info'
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

function getBoundingBoxStyle(box) {
  const scaleX = 640 / 1920
  const scaleY = 480 / 1080
  
  return {
    left: `${box.x1 * scaleX}px`,
    top: `${box.y1 * scaleY}px`,
    width: `${(box.x2 - box.x1) * scaleX}px`,
    height: `${(box.y2 - box.y1) * scaleY}px`
  }
}

function updateCurrentTime() {
  currentTime.value = dayjs().format('YYYY-MM-DD HH:mm:ss')
}

function updateFrameRate() {
  const now = Date.now()
  const elapsed = (now - lastUpdateTime.value) / 1000
  
  if (elapsed >= 1) {
    frameRate.value = Math.round(frameCount.value / elapsed)
    frameCount.value = 0
    lastUpdateTime.value = now
  }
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

watch(
  () => latestDetection.value,
  () => {
    frameCount.value++
    updateFrameRate()
  }
)

let timeInterval = null

onMounted(async () => {
  try {
    const data = await detectionApi.getBehaviors()
    behaviorTypes.value = data.behaviors || []
  } catch (error) {
    console.error('Failed to fetch behavior types:', error)
  }
  
  updateCurrentTime()
  timeInterval = setInterval(updateCurrentTime, 1000)
})

onUnmounted(() => {
  if (timeInterval) {
    clearInterval(timeInterval)
  }
})
</script>

<style scoped>
.monitor-page {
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
  align-items: center;
  gap: 12px;
}

.status-icon {
  margin-right: 6px;
}

.monitor-card {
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

.camera-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.camera-name {
  font-weight: 600;
  color: #1f2937;
}

.recording-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  background: #fff;
  border-radius: 50%;
  margin-right: 6px;
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

.camera-meta {
  display: flex;
  gap: 20px;
  color: #6b7280;
  font-size: 13px;
}

.fps-info {
  display: flex;
  align-items: center;
  gap: 4px;
}

.video-container {
  position: relative;
  width: 100%;
  height: 480px;
  background: #000;
  border-radius: 8px;
  overflow: hidden;
}

.video-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #6b7280;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
}

.placeholder-icon {
  font-size: 64px;
  margin-bottom: 16px;
  color: #4b5563;
}

.video-placeholder p {
  margin: 0;
  font-size: 14px;
}

.detection-overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.person-bounding-box {
  position: absolute;
  border: 2px solid #4ade80;
  border-radius: 4px;
}

.person-label {
  position: absolute;
  top: -24px;
  left: 0;
  background: #4ade80;
  color: #fff;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px 4px 0 0;
  font-weight: 500;
}

.confidence {
  margin-left: 4px;
  opacity: 0.9;
}

.timestamp-overlay {
  position: absolute;
  bottom: 12px;
  right: 12px;
  background: rgba(0, 0, 0, 0.7);
  color: #fff;
  padding: 6px 12px;
  border-radius: 4px;
  font-family: 'Consolas', monospace;
  font-size: 13px;
}

.detection-info-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.sidebar-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  margin-bottom: 20px;
}

.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.status-overview {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.status-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f3f4f6;
}

.status-item:last-child {
  border-bottom: none;
}

.status-label {
  color: #6b7280;
  font-size: 14px;
}

.status-value {
  font-weight: 600;
  color: #1f2937;
  font-size: 16px;
}

.status-value.has-abnormal {
  color: #f56c6c;
}

.recent-abnormal-card {
  max-height: 400px;
  overflow-y: auto;
}

.abnormal-list {
  min-height: 100px;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 30px;
  color: #6b7280;
}

.empty-state .el-icon {
  font-size: 40px;
  color: #67c23a;
  margin-bottom: 8px;
}

.empty-state p {
  margin: 0;
  font-size: 13px;
}

.abnormal-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 8px;
  border-left: 3px solid #e5e7eb;
  background: #f9fafb;
}

.abnormal-item.risk-3 {
  border-left-color: #f56c6c;
  background: #fef2f2;
}

.abnormal-item.risk-2 {
  border-left-color: #e6a23c;
  background: #fffbeb;
}

.abnormal-item.risk-1 {
  border-left-color: #409EFF;
  background: #eff6ff;
}

.abnormal-icon {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.abnormal-info {
  flex: 1;
  min-width: 0;
}

.abnormal-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  color: #1f2937;
  font-size: 14px;
  margin-bottom: 4px;
}

.abnormal-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 12px;
  color: #6b7280;
}

.abnormal-location {
  display: flex;
  align-items: center;
  gap: 4px;
}

.behavior-types {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.behavior-type-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.behavior-indicator {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  flex-shrink: 0;
  background: #9ca3af;
}

.behavior-indicator.risk-3 {
  background: #f56c6c;
}

.behavior-indicator.risk-2 {
  background: #e6a23c;
}

.behavior-indicator.risk-1 {
  background: #409EFF;
}

.behavior-details {
  flex: 1;
  min-width: 0;
}

.behavior-details .behavior-name {
  display: block;
  font-weight: 500;
  color: #1f2937;
  font-size: 13px;
}

.behavior-details .behavior-desc {
  display: block;
  font-size: 11px;
  color: #6b7280;
}
</style>
