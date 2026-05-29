<template>
  <div class="push-page">
    <div class="page-header">
      <h1>移动推送</h1>
      <div class="header-actions">
        <el-button type="primary" @click="showRegisterDialog">
          <el-icon><Iphone /></el-icon>
          注册设备
        </el-button>
        <el-button type="success" @click="showPushToAllDialog">
          <el-icon><ChatDotRound /></el-icon>
          推送全体
        </el-button>
        <el-button @click="testConnection">
          <el-icon><Connection /></el-icon>
          测试连接
        </el-button>
        <el-button @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" label-position="left">
        <el-form-item label="设备类型">
          <el-select v-model="filterForm.device_type" placeholder="全部" clearable @change="applyFilters">
            <el-option value="ios" label="iOS" />
            <el-option value="android" label="Android" />
            <el-option value="web" label="Web" />
          </el-select>
        </el-form-item>

        <el-form-item label="设备状态">
          <el-select v-model="filterForm.status" placeholder="全部" clearable @change="applyFilters">
            <el-option value="active" label="活跃" />
            <el-option value="offline" label="离线" />
            <el-option value="unregistered" label="已注销" />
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
            <span class="mini-stat-value" style="color: #409EFF;">{{ pushStore.statistics?.total_devices || 0 }}</span>
            <span class="mini-stat-label">注册设备数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #67C23A;">{{ pushStore.statistics?.active_devices || 0 }}</span>
            <span class="mini-stat-label">活跃设备数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #E6A23C;">{{ pushStore.statistics?.today_pushes || 0 }}</span>
            <span class="mini-stat-label">今日推送数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #909399;">{{ pushStore.statistics?.success_rate || '0%' }}</span>
            <span class="mini-stat-label">推送成功率</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="push-send-card">
      <template #header>
        <div class="card-header">
          <span>快速推送</span>
        </div>
      </template>
      <el-tabs v-model="activeTab" class="push-tabs">
        <el-tab-pane label="推送到全体" name="all">
          <el-form :model="pushForm" label-width="100px">
            <el-form-item label="标题">
              <el-input v-model="pushForm.title" placeholder="请输入推送标题" maxlength="50" show-word-limit />
            </el-form-item>
            <el-form-item label="内容">
              <el-input v-model="pushForm.body" type="textarea" :rows="3" placeholder="请输入推送内容" maxlength="200" show-word-limit />
            </el-form-item>
            <el-form-item label="关联告警ID">
              <el-input v-model="pushForm.alert_id" placeholder="可选，关联告警ID" />
            </el-form-item>
            <el-form-item label="风险等级">
              <el-select v-model="pushForm.risk_level" placeholder="请选择风险等级" clearable>
                <el-option :value="1" label="低风险" />
                <el-option :value="2" label="中风险" />
                <el-option :value="3" label="高风险" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="sendPush('all', false)" :loading="pushStore.loading">
                <el-icon><Promotion /></el-icon>
                立即发送
              </el-button>
              <el-button @click="sendPush('all', true)" :loading="pushStore.loading">
                <el-icon><List /></el-icon>
                加入队列
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="推送到设备" name="device">
          <el-form :model="pushForm" label-width="100px">
            <el-form-item label="选择设备">
              <el-select v-model="pushForm.device_id" placeholder="请选择目标设备" filterable>
                <el-option
                  v-for="device in pushStore.devices"
                  :key="device.device_id"
                  :label="device.device_name"
                  :value="device.device_id"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="标题">
              <el-input v-model="pushForm.title" placeholder="请输入推送标题" maxlength="50" show-word-limit />
            </el-form-item>
            <el-form-item label="内容">
              <el-input v-model="pushForm.body" type="textarea" :rows="3" placeholder="请输入推送内容" maxlength="200" show-word-limit />
            </el-form-item>
            <el-form-item label="关联告警ID">
              <el-input v-model="pushForm.alert_id" placeholder="可选，关联告警ID" />
            </el-form-item>
            <el-form-item label="风险等级">
              <el-select v-model="pushForm.risk_level" placeholder="请选择风险等级" clearable>
                <el-option :value="1" label="低风险" />
                <el-option :value="2" label="中风险" />
                <el-option :value="3" label="高风险" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="sendPush('device', false)" :loading="pushStore.loading" :disabled="!pushForm.device_id">
                <el-icon><Promotion /></el-icon>
                立即发送
              </el-button>
              <el-button @click="sendPush('device', true)" :loading="pushStore.loading" :disabled="!pushForm.device_id">
                <el-icon><List /></el-icon>
                加入队列
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="推送到用户" name="user">
          <el-form :model="pushForm" label-width="100px">
            <el-form-item label="用户ID">
              <el-input v-model="pushForm.user_id" placeholder="请输入目标用户ID" />
            </el-form-item>
            <el-form-item label="标题">
              <el-input v-model="pushForm.title" placeholder="请输入推送标题" maxlength="50" show-word-limit />
            </el-form-item>
            <el-form-item label="内容">
              <el-input v-model="pushForm.body" type="textarea" :rows="3" placeholder="请输入推送内容" maxlength="200" show-word-limit />
            </el-form-item>
            <el-form-item label="关联告警ID">
              <el-input v-model="pushForm.alert_id" placeholder="可选，关联告警ID" />
            </el-form-item>
            <el-form-item label="风险等级">
              <el-select v-model="pushForm.risk_level" placeholder="请选择风险等级" clearable>
                <el-option :value="1" label="低风险" />
                <el-option :value="2" label="中风险" />
                <el-option :value="3" label="高风险" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="sendPush('user', false)" :loading="pushStore.loading" :disabled="!pushForm.user_id">
                <el-icon><Promotion /></el-icon>
                立即发送
              </el-button>
              <el-button @click="sendPush('user', true)" :loading="pushStore.loading" :disabled="!pushForm.user_id">
                <el-icon><List /></el-icon>
                加入队列
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-card class="devices-list-card">
      <template #header>
        <div class="card-header">
          <span>设备列表</span>
        </div>
      </template>
      <el-table
        :data="filteredDevices"
        style="width: 100%"
        v-loading="pushStore.loading"
        row-key="device_id"
      >
        <el-table-column prop="device_id" label="设备ID" width="120" />
        <el-table-column prop="device_name" label="设备名称" width="140" />
        <el-table-column prop="device_type" label="设备类型" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="deviceTypeTag(row.device_type)">
              {{ row.device_type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="user_id" label="用户ID" width="120">
          <template #default="{ row }">
            {{ row.user_id || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="push_token" label="推送Token" width="180">
          <template #default="{ row }">
            <span class="token-text">{{ maskToken(row.push_token) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="registered_at" label="注册时间" width="160">
          <template #default="{ row }">
            <span class="time-text">{{ formatTime(row.registered_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="last_active" label="最后活跃时间" width="160">
          <template #default="{ row }">
            <span class="time-text">{{ row.last_active ? formatTime(row.last_active) : '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="deviceStatusTag(row.status)" size="small">
              {{ deviceStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="pushToDevice(row)">
              推送消息
            </el-button>
            <el-button size="small" @click="editDevice(row)">
              编辑
            </el-button>
            <el-button type="danger" size="small" @click="unregisterDevice(row)" :disabled="row.status === 'unregistered'">
              注销
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="devicePage"
          v-model:page-size="devicePageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="filteredDevices.length"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleDeviceSizeChange"
          @current-change="handleDevicePageChange"
        />
      </div>
    </el-card>

    <el-card class="records-list-card">
      <template #header>
        <div class="card-header">
          <span>推送历史记录</span>
        </div>
      </template>
      <el-table
        :data="pagedRecords"
        style="width: 100%"
        v-loading="pushStore.loading"
        row-key="record_id"
      >
        <el-table-column prop="record_id" label="记录ID" width="120" />
        <el-table-column prop="title" label="消息标题" width="180" />
        <el-table-column prop="target" label="接收设备" min-width="150">
          <template #default="{ row }">
            {{ row.target || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="push_type" label="推送类型" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="pushTypeTag(row.push_type)">
              {{ pushTypeText(row.push_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="risk_level" label="风险等级" width="100">
          <template #default="{ row }">
            <div v-if="row.risk_level" class="risk-level-cell">
              <div class="risk-dot" :class="`risk-${row.risk_level}`"></div>
              <span :class="`risk-text risk-${row.risk_level}`">
                {{ riskLevelText(row.risk_level) }}
              </span>
            </div>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="sent_at" label="发送时间" width="160">
          <template #default="{ row }">
            <span class="time-text">{{ row.sent_at ? formatTime(row.sent_at) : '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="recordStatusTag(row.status)" size="small">
              {{ recordStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="retry_count" label="重试次数" width="100">
          <template #default="{ row }">
            {{ row.retry_count || 0 }}
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="recordPage"
          v-model:page-size="recordPageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="pushStore.records.length"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleRecordSizeChange"
          @current-change="handleRecordPageChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="registerDialogVisible" title="注册设备" width="500px">
      <el-form :model="registerForm" label-width="100px" ref="registerFormRef">
        <el-form-item label="设备名称" prop="device_name" :rules="[{ required: true, message: '请输入设备名称', trigger: 'blur' }]">
          <el-input v-model="registerForm.device_name" placeholder="如：安保组长手机" />
        </el-form-item>
        <el-form-item label="设备类型" prop="device_type" :rules="[{ required: true, message: '请选择设备类型', trigger: 'change' }]">
          <el-select v-model="registerForm.device_type" style="width: 100%;">
            <el-option label="iOS" value="ios" />
            <el-option label="Android" value="android" />
            <el-option label="Web" value="web" />
          </el-select>
        </el-form-item>
        <el-form-item label="推送Token" prop="push_token" :rules="[{ required: true, message: '请输入推送Token', trigger: 'blur' }]">
          <el-input v-model="registerForm.push_token" placeholder="设备推送令牌" show-password />
        </el-form-item>
        <el-form-item label="用户ID">
          <el-input v-model="registerForm.user_id" placeholder="可选，关联用户ID" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="registerDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleRegister" :loading="pushStore.loading">注册</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="editDialogVisible" title="编辑设备" width="500px">
      <el-form :model="editForm" label-width="100px" ref="editFormRef">
        <el-form-item label="设备名称" prop="device_name" :rules="[{ required: true, message: '请输入设备名称', trigger: 'blur' }]">
          <el-input v-model="editForm.device_name" placeholder="如：安保组长手机" />
        </el-form-item>
        <el-form-item label="设备类型" prop="device_type" :rules="[{ required: true, message: '请选择设备类型', trigger: 'change' }]">
          <el-select v-model="editForm.device_type" style="width: 100%;">
            <el-option label="iOS" value="ios" />
            <el-option label="Android" value="android" />
            <el-option label="Web" value="web" />
          </el-select>
        </el-form-item>
        <el-form-item label="推送Token" prop="push_token" :rules="[{ required: true, message: '请输入推送Token', trigger: 'blur' }]">
          <el-input v-model="editForm.push_token" placeholder="设备推送令牌" show-password />
        </el-form-item>
        <el-form-item label="用户ID">
          <el-input v-model="editForm.user_id" placeholder="可选，关联用户ID" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleEdit" :loading="pushStore.loading">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="pushToAllDialogVisible" title="推送到全体设备" width="500px">
      <el-form :model="pushAllForm" label-width="100px">
        <el-form-item label="标题" prop="title" :rules="[{ required: true, message: '请输入推送标题', trigger: 'blur' }]">
          <el-input v-model="pushAllForm.title" placeholder="请输入推送标题" maxlength="50" show-word-limit />
        </el-form-item>
        <el-form-item label="内容" prop="body" :rules="[{ required: true, message: '请输入推送内容', trigger: 'blur' }]">
          <el-input v-model="pushAllForm.body" type="textarea" :rows="4" placeholder="请输入推送内容" maxlength="200" show-word-limit />
        </el-form-item>
        <el-form-item label="风险等级">
          <el-select v-model="pushAllForm.risk_level" placeholder="请选择风险等级" clearable>
            <el-option :value="1" label="低风险" />
            <el-option :value="2" label="中风险" />
            <el-option :value="3" label="高风险" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pushToAllDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handlePushToAll" :loading="pushStore.loading">立即发送</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { usePushStore } from '@/stores/push'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Iphone,
  ChatDotRound,
  Connection,
  Refresh,
  Search,
  Promotion,
  List
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'

const pushStore = usePushStore()

const activeTab = ref('all')
const devicePage = ref(1)
const devicePageSize = ref(10)
const recordPage = ref(1)
const recordPageSize = ref(10)

const registerDialogVisible = ref(false)
const editDialogVisible = ref(false)
const pushToAllDialogVisible = ref(false)

const registerFormRef = ref(null)
const editFormRef = ref(null)

const editingDeviceId = ref(null)

const filterForm = ref({
  device_type: null,
  status: null
})

const pushForm = ref({
  title: '',
  body: '',
  alert_id: '',
  risk_level: null,
  device_id: '',
  user_id: ''
})

const registerForm = ref({
  device_name: '',
  device_type: 'ios',
  push_token: '',
  user_id: ''
})

const editForm = ref({
  device_name: '',
  device_type: 'ios',
  push_token: '',
  user_id: ''
})

const pushAllForm = ref({
  title: '',
  body: '',
  risk_level: null
})

const filteredDevices = computed(() => {
  let devices = pushStore.devices

  if (filterForm.value.device_type) {
    devices = devices.filter(d => d.device_type === filterForm.value.device_type)
  }

  if (filterForm.value.status) {
    devices = devices.filter(d => d.status === filterForm.value.status)
  }

  return devices
})

const pagedRecords = computed(() => {
  const start = (recordPage.value - 1) * recordPageSize.value
  const end = start + recordPageSize.value
  return pushStore.records.slice(start, end)
})

function formatTime(timestamp) {
  return dayjs(timestamp).format('YYYY-MM-DD HH:mm:ss')
}

function maskToken(token) {
  if (!token) return '-'
  if (token.length <= 8) return token
  return token.slice(0, 4) + '****' + token.slice(-4)
}

function deviceTypeTag(type) {
  const types = { ios: 'primary', android: 'success', web: 'info' }
  return types[type] || 'info'
}

function deviceStatusTag(status) {
  const types = { active: 'success', offline: 'warning', unregistered: 'info' }
  return types[status] || 'info'
}

function deviceStatusText(status) {
  const map = { active: '活跃', offline: '离线', unregistered: '已注销' }
  return map[status] || status
}

function pushTypeTag(type) {
  const types = { all: 'danger', device: 'primary', user: 'success' }
  return types[type] || 'info'
}

function pushTypeText(type) {
  const map = { all: '全体', device: '设备', user: '用户' }
  return map[type] || type
}

function recordStatusTag(status) {
  const types = {
    success: 'success',
    failed: 'danger',
    queued: 'warning',
    retrying: 'primary'
  }
  return types[status] || 'info'
}

function recordStatusText(status) {
  const map = {
    success: '成功',
    failed: '失败',
    queued: '队列中',
    retrying: '重试中'
  }
  return map[status] || status
}

function riskLevelText(level) {
  const map = { 1: '低风险', 2: '中风险', 3: '高风险' }
  return map[level] || '未知'
}

function applyFilters() {
  devicePage.value = 1
}

function resetFilters() {
  filterForm.value = {
    device_type: null,
    status: null
  }
  devicePage.value = 1
}

async function refreshData() {
  try {
    await Promise.all([
      pushStore.fetchDevices(),
      pushStore.fetchRecords({ limit: 200 }),
      pushStore.fetchStatistics()
    ])
    ElMessage.success('已刷新')
  } catch (error) {
    ElMessage.error('刷新失败')
  }
}

async function testConnection() {
  try {
    const result = await pushStore.testConnection()
    ElMessage.success(`连接测试成功：${result.message || '服务正常'}`)
  } catch (error) {
    ElMessage.error(error.message || '连接测试失败')
  }
}

function showRegisterDialog() {
  registerForm.value = {
    device_name: '',
    device_type: 'ios',
    push_token: '',
    user_id: ''
  }
  registerDialogVisible.value = true
}

async function handleRegister() {
  if (!registerFormRef.value) return

  try {
    await registerFormRef.value.validate()
    await pushStore.registerDevice(registerForm.value)
    ElMessage.success('设备注册成功')
    registerDialogVisible.value = false
    pushStore.fetchStatistics()
  } catch (error) {
    if (error !== false) {
      ElMessage.error(error.message || '注册失败')
    }
  }
}

function editDevice(row) {
  editingDeviceId.value = row.device_id
  editForm.value = {
    device_name: row.device_name,
    device_type: row.device_type,
    push_token: row.push_token,
    user_id: row.user_id || ''
  }
  editDialogVisible.value = true
}

async function handleEdit() {
  if (!editFormRef.value || !editingDeviceId.value) return

  try {
    await editFormRef.value.validate()
    await pushStore.updateDevice(editingDeviceId.value, editForm.value)
    ElMessage.success('设备更新成功')
    editDialogVisible.value = false
  } catch (error) {
    if (error !== false) {
      ElMessage.error(error.message || '更新失败')
    }
  }
}

async function unregisterDevice(row) {
  try {
    await ElMessageBox.confirm(
      `确认注销设备"${row.device_name}"？注销后该设备将无法接收推送。`,
      '确认注销',
      {
        confirmButtonText: '确认',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await pushStore.unregisterDevice(row.device_id)
    ElMessage.success('设备已注销')
    pushStore.fetchStatistics()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '注销失败')
    }
  }
}

function pushToDevice(row) {
  activeTab.value = 'device'
  pushForm.value = {
    title: '',
    body: '',
    alert_id: '',
    risk_level: null,
    device_id: row.device_id,
    user_id: ''
  }
}

function showPushToAllDialog() {
  pushAllForm.value = {
    title: '',
    body: '',
    risk_level: null
  }
  pushToAllDialogVisible.value = true
}

async function handlePushToAll() {
  if (!pushAllForm.value.title || !pushAllForm.value.body) {
    ElMessage.warning('请填写标题和内容')
    return
  }

  try {
    const result = await pushStore.pushToAll({
      title: pushAllForm.value.title,
      body: pushAllForm.value.body,
      risk_level: pushAllForm.value.risk_level
    })
    ElMessage.success(`推送完成：成功 ${result.sent_count || 0}，失败 ${result.failed_count || 0}`)
    pushToAllDialogVisible.value = false
    pushStore.fetchRecords({ limit: 200 })
    pushStore.fetchStatistics()
  } catch (error) {
    ElMessage.error(error.message || '推送失败')
  }
}

async function sendPush(type, queue = false) {
  if (!pushForm.value.title || !pushForm.value.body) {
    ElMessage.warning('请填写标题和内容')
    return
  }

  const params = {
    title: pushForm.value.title,
    body: pushForm.value.body,
    alert_id: pushForm.value.alert_id || undefined,
    risk_level: pushForm.value.risk_level
  }

  if (queue) {
    params.queue = true
  }

  try {
    let result
    if (type === 'all') {
      result = await pushStore.pushToAll(params)
    } else if (type === 'device') {
      if (!pushForm.value.device_id) {
        ElMessage.warning('请选择目标设备')
        return
      }
      result = await pushStore.pushToDevice(pushForm.value.device_id, params)
    } else if (type === 'user') {
      if (!pushForm.value.user_id) {
        ElMessage.warning('请输入目标用户ID')
        return
      }
      result = await pushStore.pushToUser(pushForm.value.user_id, params)
    }

    if (queue) {
      ElMessage.success('已加入推送队列')
    } else {
      ElMessage.success(`推送完成：成功 ${result?.sent_count || 0}，失败 ${result?.failed_count || 0}`)
    }

    pushForm.value = {
      title: '',
      body: '',
      alert_id: '',
      risk_level: null,
      device_id: '',
      user_id: ''
    }

    pushStore.fetchRecords({ limit: 200 })
    pushStore.fetchStatistics()
  } catch (error) {
    ElMessage.error(error.message || '推送失败')
  }
}

function handleDeviceSizeChange(val) {
  devicePageSize.value = val
  devicePage.value = 1
}

function handleDevicePageChange(val) {
  devicePage.value = val
}

function handleRecordSizeChange(val) {
  recordPageSize.value = val
  recordPage.value = 1
}

function handleRecordPageChange(val) {
  recordPage.value = val
}

onMounted(() => {
  pushStore.fetchDevices()
  pushStore.fetchRecords({ limit: 200 })
  pushStore.fetchStatistics()
})
</script>

<style scoped>
.push-page {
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

.push-send-card,
.devices-list-card,
.records-list-card {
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

.push-tabs {
  margin-top: 10px;
}

.time-text {
  color: #6b7280;
  font-size: 13px;
  font-family: 'Consolas', monospace;
}

.token-text {
  font-family: 'Consolas', monospace;
  color: #6b7280;
  font-size: 13px;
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

.pagination-container {
  display: flex;
  justify-content: flex-end;
  padding-top: 20px;
  border-top: 1px solid #f3f4f6;
  margin-top: 20px;
}
</style>
