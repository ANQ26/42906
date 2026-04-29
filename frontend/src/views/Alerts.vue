<template>
  <div class="alerts-page">
    <div class="page-header">
      <h1>告警管理</h1>
      <div class="header-actions">
        <el-badge :value="alertStore.unacknowledgedCount" class="unread-badge">
          <el-button type="primary" @click="showOnlyUnacknowledged = !showOnlyUnacknowledged">
            {{ showOnlyUnacknowledged ? '显示全部' : '只看未处理' }}
          </el-button>
        </el-badge>
        <el-button @click="refreshAlerts">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>
    
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" label-position="left">
        <el-form-item label="风险等级">
          <el-select v-model="filterForm.risk_level" placeholder="全部" clearable @change="applyFilters">
            <el-option :value="3" label="高风险" />
            <el-option :value="2" label="中风险" />
            <el-option :value="1" label="低风险" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="处理状态">
          <el-select v-model="filterForm.is_acknowledged" placeholder="全部" clearable @change="applyFilters">
            <el-option :value="false" label="未处理" />
            <el-option :value="true" label="已处理" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="filterForm.time_range"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            value-format="YYYY-MM-DD HH:mm:ss"
            @change="applyFilters"
          />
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
            <span class="mini-stat-value" style="color: #f56c6c;">{{ alertStore.statistics?.high_risk || 0 }}</span>
            <span class="mini-stat-label">高风险</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #e6a23c;">{{ alertStore.statistics?.medium_risk || 0 }}</span>
            <span class="mini-stat-label">中风险</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #409EFF;">{{ alertStore.statistics?.low_risk || 0 }}</span>
            <span class="mini-stat-label">低风险</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #909399;">{{ alertStore.statistics?.total_alerts || 0 }}</span>
            <span class="mini-stat-label">总计</span>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card class="alerts-list-card">
      <el-table
        :data="filteredAlerts"
        style="width: 100%"
        v-loading="alertStore.loading"
        row-key="alert_id"
        :expand-row-keys="expandedRows"
        @expand-change="handleExpandChange"
      >
        <el-table-column type="expand">
          <template #default="{ row }">
            <div class="alert-detail">
              <el-descriptions :column="2" border size="small">
                <el-descriptions-item label="告警ID">{{ row.alert_id }}</el-descriptions-item>
                <el-descriptions-item label="检测置信度">
                  {{ (row.confidence * 100).toFixed(1) }}%
                </el-descriptions-item>
                <el-descriptions-item label="检测位置" :span="2">
                  {{ row.location || '未知' }}
                </el-descriptions-item>
                
                <template v-if="row.semantic_analysis">
                  <el-descriptions-item label="事件描述" :span="2">
                    {{ row.semantic_analysis.event_summary }}
                  </el-descriptions-item>
                  <el-descriptions-item label="风险描述" :span="2">
                    {{ row.semantic_analysis.risk_description }}
                  </el-descriptions-item>
                  <el-descriptions-item label="建议措施" :span="2">
                    <ul class="suggested-actions">
                      <li v-for="(action, index) in row.semantic_analysis.suggested_actions" :key="index">
                        {{ action }}
                      </li>
                    </ul>
                  </el-descriptions-item>
                </template>
                
                <el-descriptions-item label="处理状态" :span="2">
                  <el-tag :type="row.is_acknowledged ? 'success' : 'danger'" size="large">
                    {{ row.is_acknowledged ? '已处理' : '待处理' }}
                  </el-tag>
                  <span v-if="row.acknowledged_at" class="ack-time">
                    处理时间：{{ formatTime(row.acknowledged_at) }}
                  </span>
                </el-descriptions-item>
                
                <el-descriptions-item label="备注" :span="2">
                  <el-input
                    v-model="row.notes"
                    type="textarea"
                    :rows="2"
                    placeholder="添加备注..."
                    @change="saveNotes(row)"
                  />
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="timestamp" label="时间" width="160">
          <template #default="{ row }">
            <span class="time-text">{{ formatTime(row.timestamp) }}</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="behavior_name" label="异常行为" width="120">
          <template #default="{ row }">
            <el-tag :type="riskTagType(row.risk_level)" size="small">
              {{ row.behavior_name }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="risk_level" label="风险等级" width="100">
          <template #default="{ row }">
            <div class="risk-level-cell">
              <div class="risk-dot" :class="`risk-${row.risk_level}`"></div>
              <span :class="`risk-text risk-${row.risk_level}`">
                {{ riskLevelText(row.risk_level) }}
              </span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="location" label="位置" width="120">
          <template #default="{ row }">
            <span class="location-text">
              <el-icon><Location /></el-icon>
              {{ row.location || '未知' }}
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="is_acknowledged" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_acknowledged ? 'success' : 'danger'" size="small">
              {{ row.is_acknowledged ? '已处理' : '待处理' }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="!row.is_acknowledged"
              type="primary"
              size="small"
              @click="acknowledgeAlert(row)"
            >
              确认处理
            </el-button>
            <el-button size="small" @click="toggleExpand(row)">
              查看详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="filteredAlerts.length"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAlertStore } from '@/stores/alert'
import { useWebSocketStore } from '@/stores/websocket'
import { alertsApi } from '@/utils/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'

const route = useRoute()
const alertStore = useAlertStore()
const websocketStore = useWebSocketStore()

const showOnlyUnacknowledged = ref(false)
const expandedRows = ref([])
const currentPage = ref(1)
const pageSize = ref(20)

const filterForm = ref({
  risk_level: null,
  is_acknowledged: null,
  time_range: null
})

const filteredAlerts = computed(() => {
  let alerts = alertStore.alerts
  
  if (showOnlyUnacknowledged.value) {
    alerts = alerts.filter(a => !a.is_acknowledged)
  }
  
  if (filterForm.value.risk_level !== null) {
    alerts = alerts.filter(a => a.risk_level === filterForm.value.risk_level)
  }
  
  if (filterForm.value.is_acknowledged !== null) {
    alerts = alerts.filter(a => a.is_acknowledged === filterForm.value.is_acknowledged)
  }
  
  if (filterForm.value.time_range && filterForm.value.time_range.length === 2) {
    const [start, end] = filterForm.value.time_range
    alerts = alerts.filter(a => {
      const time = dayjs(a.timestamp)
      return time.isAfter(start) && time.isBefore(end)
    })
  }
  
  return alerts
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
  return dayjs(timestamp).format('YYYY-MM-DD HH:mm:ss')
}

function applyFilters() {
  currentPage.value = 1
}

function resetFilters() {
  filterForm.value = {
    risk_level: null,
    is_acknowledged: null,
    time_range: null
  }
  showOnlyUnacknowledged.value = false
  currentPage.value = 1
}

function refreshAlerts() {
  alertStore.fetchAlerts({ limit: 500 })
  alertStore.fetchStatistics()
  ElMessage.success('已刷新')
}

async function acknowledgeAlert(row) {
  try {
    await ElMessageBox.confirm(
      `确认将此告警标记为已处理？\n行为：${row.behavior_name}`,
      '确认处理',
      {
        confirmButtonText: '确认',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await alertStore.acknowledgeAlert(row.alert_id)
    websocketStore.acknowledgeAlert(row.alert_id)
    ElMessage.success('已标记为已处理')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('操作失败')
    }
  }
}

async function saveNotes(row) {
  try {
    await alertsApi.updateNotes(row.alert_id, row.notes || '')
    ElMessage.success('备注已保存')
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

function toggleExpand(row) {
  const index = expandedRows.value.indexOf(row.alert_id)
  if (index > -1) {
    expandedRows.value.splice(index, 1)
  } else {
    expandedRows.value.push(row.alert_id)
  }
}

function handleExpandChange(row, expandedRows) {
  this.expandedRows = expandedRows.map(r => r.alert_id)
}

function handleSizeChange(val) {
  pageSize.value = val
}

function handleCurrentChange(val) {
  currentPage.value = val
}

watch(
  () => route.query.alertId,
  (alertId) => {
    if (alertId) {
      expandedRows.value = [alertId]
    }
  },
  { immediate: true }
)

onMounted(() => {
  alertStore.fetchAlerts({ limit: 500 })
  alertStore.fetchStatistics()
})
</script>

<style scoped>
.alerts-page {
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

.unread-badge {
  margin-left: 8px;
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

.alerts-list-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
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
  background: #409EFF;
  box-shadow: 0 0 8px rgba(64, 158, 255, 0.5);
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
  color: #409EFF;
}

.location-text {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #6b7280;
  font-size: 13px;
}

.alert-detail {
  padding: 8px 20px;
  background: #f9fafb;
  margin: -12px -20px;
}

.suggested-actions {
  margin: 0;
  padding-left: 16px;
}

.suggested-actions li {
  margin: 4px 0;
  color: #374151;
  font-size: 13px;
}

.ack-time {
  margin-left: 12px;
  color: #6b7280;
  font-size: 12px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  padding-top: 20px;
  border-top: 1px solid #f3f4f6;
  margin-top: 20px;
}
</style>
