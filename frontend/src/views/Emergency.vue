<template>
  <div class="emergency-page">
    <div class="page-header">
      <h1>应急联动</h1>
      <div class="header-actions">
        <el-button type="danger" size="large" @click="handleOneClickEmergency" :loading="emergencyStore.loading">
          <el-icon :size="20"><WarningFilled /></el-icon>
          一键应急
        </el-button>
        <el-button @click="refreshData">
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

        <el-form-item label="预案状态">
          <el-select v-model="filterForm.is_enabled" placeholder="全部" clearable @change="applyFilters">
            <el-option :value="true" label="已启用" />
            <el-option :value="false" label="已禁用" />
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
            <span class="mini-stat-value" style="color: #f56c6c;">{{ emergencyStore.statistics?.active_responses || 0 }}</span>
            <span class="mini-stat-label">活跃响应数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #e6a23c;">{{ emergencyStore.statistics?.today_responses || 0 }}</span>
            <span class="mini-stat-label">今日响应数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #409EFF;">{{ emergencyStore.statistics?.total_procedures || 0 }}</span>
            <span class="mini-stat-label">总预案数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #909399;">{{ emergencyStore.statistics?.avg_response_time || 0 }}分钟</span>
            <span class="mini-stat-label">平均响应时间</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="procedures-card">
      <template #header>
        <div class="card-header">
          <span class="card-title">应急预案列表</span>
          <span class="card-subtitle">共 {{ filteredProcedures.length }} 个预案</span>
        </div>
      </template>
      <div class="procedures-grid" v-loading="emergencyStore.loading">
        <el-card
          v-for="proc in filteredProcedures"
          :key="proc.procedure_id"
          class="procedure-card"
          shadow="hover"
        >
          <div class="proc-header">
            <div class="proc-title">{{ proc.name }}</div>
            <el-tag :type="proc.is_enabled ? 'success' : 'info'" size="small">
              {{ proc.is_enabled ? '已启用' : '已禁用' }}
            </el-tag>
          </div>
          <div class="proc-meta">
            <div class="risk-level-cell">
              <div class="risk-dot" :class="`risk-${proc.risk_level}`"></div>
              <span :class="`risk-text risk-${proc.risk_level}`">
                {{ riskLevelText(proc.risk_level) }}
              </span>
            </div>
          </div>
          <div class="proc-stats">
            <div class="proc-stat-item">
              <el-icon><List /></el-icon>
              <span>{{ proc.steps?.length || 0 }} 步骤</span>
            </div>
            <div class="proc-stat-item">
              <el-icon><User /></el-icon>
              <span>{{ proc.contacts?.length || 0 }} 联系人</span>
            </div>
          </div>
          <div class="proc-actions">
            <el-button
              type="primary"
              size="small"
              @click="handleStartProcedure(proc)"
              :disabled="!proc.is_enabled"
            >
              启动
            </el-button>
          </div>
        </el-card>
      </div>
    </el-card>

    <el-card class="responses-card">
      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <el-tab-pane label="活跃响应" name="active">
          <el-table
            :data="emergencyStore.activeResponses"
            style="width: 100%"
            v-loading="emergencyStore.loading"
            row-key="response_id"
          >
            <el-table-column prop="response_id" label="响应ID" width="120" />
            <el-table-column prop="related_alert" label="关联告警" width="120">
              <template #default="{ row }">
                <el-tag v-if="row.related_alert" type="warning" size="small">{{ row.related_alert }}</el-tag>
                <span v-else class="text-muted">-</span>
              </template>
            </el-table-column>
            <el-table-column prop="procedure_name" label="预案名称" min-width="150" />
            <el-table-column prop="trigger_time" label="触发时间" width="160">
              <template #default="{ row }">
                <span class="time-text">{{ formatTime(row.trigger_time) }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="当前状态" width="100">
              <template #default="{ row }">
                <el-tag :type="statusTagType(row.status)" size="small">
                  {{ statusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="progress" label="进度" width="180">
              <template #default="{ row }">
                <div class="progress-cell">
                  <el-progress
                    :percentage="row.progress || 0"
                    :status="row.status === 'completed' ? 'success' : ''"
                    :stroke-width="6"
                  />
                  <span class="progress-text">{{ row.progress || 0 }}%</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="240" fixed="right">
              <template #default="{ row }">
                <el-button size="small" type="primary" @click="handleUpdateStatus(row)">
                  更新状态
                </el-button>
                <el-button size="small" @click="handleAddNote(row)">
                  添加备注
                </el-button>
                <el-button size="small" @click="handleViewDetail(row)">
                  查看详情
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="响应历史" name="history">
          <el-table
            :data="emergencyStore.responseHistory"
            style="width: 100%"
            v-loading="emergencyStore.loading"
            row-key="response_id"
          >
            <el-table-column prop="response_id" label="响应ID" width="120" />
            <el-table-column prop="procedure_name" label="预案名称" min-width="150" />
            <el-table-column prop="trigger_time" label="触发时间" width="160">
              <template #default="{ row }">
                <span class="time-text">{{ formatTime(row.trigger_time) }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="complete_time" label="完成时间" width="160">
              <template #default="{ row }">
                <span class="time-text">{{ row.complete_time ? formatTime(row.complete_time) : '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="duration" label="持续时间" width="100">
              <template #default="{ row }">
                <span>{{ row.duration ? row.duration + '分钟' : '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="statusTagType(row.status)" size="small">
                  {{ statusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="operator" label="操作人" width="100">
              <template #default="{ row }">
                <span>{{ row.operator || '系统' }}</span>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="statusDialogVisible" title="更新响应状态" width="400px">
      <el-form :model="statusForm" label-width="80px">
        <el-form-item label="当前状态">
          <el-select v-model="statusForm.status">
            <el-option value="in_progress" label="进行中" />
            <el-option value="paused" label="已暂停" />
            <el-option value="completed" label="已完成" />
            <el-option value="cancelled" label="已取消" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input
            v-model="statusForm.notes"
            type="textarea"
            :rows="3"
            placeholder="请输入备注信息..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="statusDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmUpdateStatus" :loading="updatingStatus">确认</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="noteDialogVisible" title="添加备注" width="400px">
      <el-form label-width="80px">
        <el-form-item label="备注内容">
          <el-input
            v-model="noteContent"
            type="textarea"
            :rows="4"
            placeholder="请输入备注信息..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="noteDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmAddNote" :loading="addingNote">确认</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" title="响应详情" width="600px">
      <div v-if="selectedResponse">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="响应ID">{{ selectedResponse.response_id }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusTagType(selectedResponse.status)" size="small">
              {{ statusText(selectedResponse.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="预案名称" :span="2">{{ selectedResponse.procedure_name }}</el-descriptions-item>
          <el-descriptions-item label="触发时间">{{ formatTime(selectedResponse.trigger_time) }}</el-descriptions-item>
          <el-descriptions-item label="操作人">{{ selectedResponse.operator || '系统' }}</el-descriptions-item>
          <el-descriptions-item label="当前进度" :span="2">
            <el-progress
              :percentage="selectedResponse.progress || 0"
              :status="selectedResponse.status === 'completed' ? 'success' : ''"
            />
          </el-descriptions-item>
          <el-descriptions-item label="执行步骤" :span="2">
            <div v-if="selectedResponse.executed_steps && selectedResponse.executed_steps.length > 0">
              <el-steps :active="selectedResponse.current_step || 0" size="small">
                <el-step
                  v-for="(step, idx) in selectedResponse.executed_steps"
                  :key="idx"
                  :title="step.description || `步骤 ${idx + 1}`"
                />
              </el-steps>
            </div>
            <span v-else class="text-muted">暂无执行步骤</span>
          </el-descriptions-item>
          <el-descriptions-item label="备注" :span="2">
            <span v-if="selectedResponse.notes">{{ selectedResponse.notes }}</span>
            <span v-else class="text-muted">暂无备注</span>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useEmergencyStore } from '@/stores/emergency'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Search, WarningFilled, List, User } from '@element-plus/icons-vue'
import dayjs from 'dayjs'

const emergencyStore = useEmergencyStore()

const activeTab = ref('active')
const filterForm = ref({
  risk_level: null,
  is_enabled: null
})

const statusDialogVisible = ref(false)
const noteDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const selectedResponse = ref(null)
const statusForm = ref({
  status: '',
  notes: ''
})
const noteContent = ref('')
const updatingStatus = ref(false)
const addingNote = ref(false)

const filteredProcedures = computed(() => {
  let procedures = emergencyStore.procedures

  if (filterForm.value.risk_level !== null) {
    procedures = procedures.filter(p => p.risk_level === filterForm.value.risk_level)
  }

  if (filterForm.value.is_enabled !== null) {
    procedures = procedures.filter(p => p.is_enabled === filterForm.value.is_enabled)
  }

  return procedures
})

function riskLevelText(level) {
  const map = { 1: '低风险', 2: '中风险', 3: '高风险' }
  return map[level] || '未知'
}

function statusTagType(status) {
  const types = {
    'in_progress': 'warning',
    'paused': 'info',
    'completed': 'success',
    'cancelled': 'info'
  }
  return types[status] || 'info'
}

function statusText(status) {
  const map = {
    'in_progress': '进行中',
    'paused': '已暂停',
    'completed': '已完成',
    'cancelled': '已取消'
  }
  return map[status] || status
}

function formatTime(timestamp) {
  return dayjs(timestamp).format('YYYY-MM-DD HH:mm:ss')
}

function applyFilters() {
}

function resetFilters() {
  filterForm.value = {
    risk_level: null,
    is_enabled: null
  }
}

async function refreshData() {
  await Promise.all([
    emergencyStore.fetchProcedures(),
    emergencyStore.fetchActiveResponses(),
    emergencyStore.fetchResponseHistory(),
    emergencyStore.fetchStatistics()
  ])
  ElMessage.success('已刷新')
}

async function handleOneClickEmergency() {
  try {
    await ElMessageBox.confirm(
      '确认触发一键应急响应？将立即启动最高优先级应急预案并通知所有相关人员。',
      '一键应急确认',
      {
        confirmButtonText: '立即触发',
        cancelButtonText: '取消',
        type: 'error',
        confirmButtonClass: 'el-button--danger'
      }
    )

    await emergencyStore.triggerEmergency({
      procedure_id: 'emergency_001',
      operator: '管理员',
      is_one_click: true
    })
    ElMessage.success('一键应急响应已触发')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('触发失败')
    }
  }
}

async function handleStartProcedure(proc) {
  try {
    await ElMessageBox.confirm(
      `确认启动应急预案"${proc.name}"？`,
      '启动预案确认',
      {
        confirmButtonText: '启动',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await emergencyStore.triggerEmergency({
      procedure_id: proc.procedure_id,
      operator: '管理员'
    })
    ElMessage.success('预案已启动')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('启动失败')
    }
  }
}

function handleUpdateStatus(row) {
  selectedResponse.value = row
  statusForm.value = {
    status: row.status,
    notes: ''
  }
  statusDialogVisible.value = true
}

async function confirmUpdateStatus() {
  if (!statusForm.value.status) {
    ElMessage.warning('请选择状态')
    return
  }

  updatingStatus.value = true
  try {
    await emergencyStore.updateResponseStatus(
      selectedResponse.value.response_id,
      statusForm.value.status,
      statusForm.value.notes
    )
    ElMessage.success('状态已更新')
    statusDialogVisible.value = false
  } catch (error) {
    ElMessage.error('更新失败')
  } finally {
    updatingStatus.value = false
  }
}

function handleAddNote(row) {
  selectedResponse.value = row
  noteContent.value = ''
  noteDialogVisible.value = true
}

async function confirmAddNote() {
  if (!noteContent.value.trim()) {
    ElMessage.warning('请输入备注内容')
    return
  }

  addingNote.value = true
  try {
    await emergencyStore.addResponseNote(
      selectedResponse.value.response_id,
      noteContent.value.trim()
    )
    ElMessage.success('备注已添加')
    noteDialogVisible.value = false
  } catch (error) {
    ElMessage.error('添加失败')
  } finally {
    addingNote.value = false
  }
}

async function handleViewDetail(row) {
  selectedResponse.value = row
  detailDialogVisible.value = true
}

function handleTabChange(tab) {
  if (tab === 'active') {
    emergencyStore.fetchActiveResponses()
  } else if (tab === 'history') {
    emergencyStore.fetchResponseHistory()
  }
}

onMounted(() => {
  emergencyStore.fetchProcedures()
  emergencyStore.fetchActiveResponses()
  emergencyStore.fetchResponseHistory()
  emergencyStore.fetchStatistics()
})
</script>

<style scoped>
.emergency-page {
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

.procedures-card,
.responses-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.card-title {
  font-weight: 600;
  font-size: 16px;
  color: #1f2937;
}

.card-subtitle {
  font-size: 13px;
  color: #909399;
}

.procedures-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 16px;
}

.procedure-card {
  border-radius: 12px;
  transition: all 0.3s ease;
}

.proc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.proc-title {
  font-weight: 600;
  font-size: 15px;
  color: #1f2937;
}

.proc-meta {
  margin-bottom: 12px;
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

.proc-stats {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
}

.proc-stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #6b7280;
}

.proc-actions {
  display: flex;
  justify-content: flex-end;
}

.time-text {
  color: #6b7280;
  font-size: 13px;
  font-family: 'Consolas', monospace;
}

.progress-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.progress-text {
  font-size: 12px;
  color: #6b7280;
  min-width: 36px;
}

.text-muted {
  color: #c0c4cc;
}
</style>
