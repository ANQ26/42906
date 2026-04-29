<template>
  <div class="notification-container">
    <transition-group name="notification-list" tag="div">
      <div
        v-for="notification in visibleNotifications"
        :key="notification.alert_id"
        class="notification-item"
        :class="`risk-${notification.risk_level}`"
      >
        <div class="notification-header">
          <div class="notification-icon">
            <el-icon v-if="notification.risk_level === 3" color="#f56c6c"><Warning /></el-icon>
            <el-icon v-else-if="notification.risk_level === 2" color="#e6a23c"><WarningFilled /></el-icon>
            <el-icon v-else color="#409EFF"><InfoFilled /></el-icon>
          </div>
          <div class="notification-title">
            <span class="behavior-name">{{ notification.behavior_name }}</span>
            <span class="risk-badge" :class="`risk-${notification.risk_level}`">
              {{ riskLevelText(notification.risk_level) }}
            </span>
          </div>
          <el-button
            type="text"
            class="close-btn"
            @click="dismiss(notification.alert_id)"
          >
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
        
        <div class="notification-content">
          <p v-if="notification.semantic_analysis?.event_summary" class="summary">
            {{ notification.semantic_analysis.event_summary }}
          </p>
          <p v-else class="summary">
            检测到异常行为，位置：{{ notification.location || '未知' }}
          </p>
          
          <div class="notification-meta">
            <span class="time">{{ formatTime(notification.timestamp) }}</span>
            <span v-if="notification.location" class="location">
              <el-icon><Location /></el-icon>
              {{ notification.location }}
            </span>
          </div>
        </div>
        
        <div class="notification-actions">
          <el-button type="primary" size="small" @click="acknowledge(notification)">
            确认处理
          </el-button>
          <el-button size="small" @click="viewDetail(notification)">
            查看详情
          </el-button>
        </div>
      </div>
    </transition-group>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAlertStore } from '@/stores/alert'
import { useWebSocketStore } from '@/stores/websocket'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'

const alertStore = useAlertStore()
const websocketStore = useWebSocketStore()
const router = useRouter()

const visibleNotifications = computed(() => {
  return alertStore.notificationQueue.filter(n => !n.is_acknowledged).slice(0, 5)
})

function riskLevelText(level) {
  const map = { 1: '低风险', 2: '中风险', 3: '高风险' }
  return map[level] || '未知'
}

function formatTime(timestamp) {
  return dayjs(timestamp).format('MM-DD HH:mm:ss')
}

function dismiss(alertId) {
  alertStore.removeNotification(alertId)
}

async function acknowledge(notification) {
  try {
    await alertStore.acknowledgeAlert(notification.alert_id)
    websocketStore.acknowledgeAlert(notification.alert_id)
    dismiss(notification.alert_id)
    ElMessage.success('已确认处理该告警')
  } catch (error) {
    ElMessage.error('确认失败，请重试')
  }
}

function viewDetail(notification) {
  router.push({
    path: '/alerts',
    query: { alertId: notification.alert_id }
  })
  dismiss(notification.alert_id)
}
</script>

<style scoped>
.notification-container {
  position: fixed;
  top: 20px;
  right: 20px;
  z-index: 9999;
  max-width: 400px;
  pointer-events: none;
}

.notification-item {
  pointer-events: auto;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  margin-bottom: 12px;
  overflow: hidden;
  transition: all 0.3s ease;
}

.notification-item.risk-3 {
  border-left: 4px solid #f56c6c;
}

.notification-item.risk-2 {
  border-left: 4px solid #e6a23c;
}

.notification-item.risk-1 {
  border-left: 4px solid #409EFF;
}

.notification-list-enter-active,
.notification-list-leave-active {
  transition: all 0.3s ease;
}

.notification-list-enter-from,
.notification-list-leave-to {
  opacity: 0;
  transform: translateX(100%);
}

.notification-header {
  display: flex;
  align-items: center;
  padding: 12px 16px 8px;
  background: linear-gradient(90deg, rgba(248, 249, 250, 1) 0%, rgba(255, 255, 255, 1) 100%);
}

.notification-icon {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  margin-right: 12px;
  font-size: 20px;
}

.risk-3 .notification-icon {
  background: #fef2f2;
}

.risk-2 .notification-icon {
  background: #fffbeb;
}

.risk-1 .notification-icon {
  background: #eff6ff;
}

.notification-title {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
}

.behavior-name {
  font-weight: 600;
  font-size: 14px;
  color: #1f2937;
}

.risk-badge {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 500;
}

.risk-badge.risk-3 {
  background: #fef2f2;
  color: #dc2626;
}

.risk-badge.risk-2 {
  background: #fffbeb;
  color: #d97706;
}

.risk-badge.risk-1 {
  background: #eff6ff;
  color: #2563eb;
}

.close-btn {
  color: #9ca3af;
  padding: 4px;
}

.close-btn:hover {
  color: #4b5563;
}

.notification-content {
  padding: 0 16px 12px;
}

.summary {
  font-size: 13px;
  color: #4b5563;
  line-height: 1.5;
  margin: 0 0 8px;
}

.notification-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #9ca3af;
}

.location {
  display: flex;
  align-items: center;
  gap: 4px;
}

.notification-actions {
  padding: 8px 16px 12px;
  display: flex;
  gap: 8px;
  border-top: 1px solid #f3f4f6;
}
</style>
