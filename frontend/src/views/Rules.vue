<template>
  <div class="rules-page">
    <div class="page-header">
      <h1>规则配置</h1>
      <div class="header-actions">
        <el-button type="primary" @click="showCreateDialog">
          <el-icon><Plus /></el-icon>
          新建规则
        </el-button>
        <el-button @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
        <el-button type="warning" @click="showBatchEvaluateDialog">
          <el-icon><DataAnalysis /></el-icon>
          批量评估
        </el-button>
      </div>
    </div>

    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" label-position="left">
        <el-form-item label="行为类型">
          <el-select v-model="filterForm.behavior_type" placeholder="全部" clearable @change="applyFilters">
            <el-option value="fighting" label="追逐斗殴" />
            <el-option value="climbing" label="违规攀爬" />
            <el-option value="weapon" label="危险物品" />
            <el-option value="running" label="异常奔跑" />
            <el-option value="loitering" label="异常徘徊" />
            <el-option value="crowd" label="人群聚集" />
          </el-select>
        </el-form-item>

        <el-form-item label="启用状态">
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
            <span class="mini-stat-value" style="color: #667eea;">{{ rulesStore.statistics?.total_rules || 0 }}</span>
            <span class="mini-stat-label">总规则数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #43e97b;">{{ rulesStore.statistics?.enabled_rules || 0 }}</span>
            <span class="mini-stat-label">启用规则数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #4facfe;">{{ rulesStore.statistics?.today_triggers || 0 }}</span>
            <span class="mini-stat-label">今日触发次数</span>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="6">
        <el-card class="mini-stat-card">
          <div class="mini-stat-content">
            <span class="mini-stat-value" style="color: #f56c6c;">{{ rulesStore.statistics?.high_risk_rules || 0 }}</span>
            <span class="mini-stat-label">高风险规则数</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="metadata-card">
      <template #header>
        <div class="card-header">
          <span>规则元数据说明</span>
        </div>
      </template>
      <el-tabs v-model="activeMetadataTab">
        <el-tab-pane label="可用操作符" name="operators">
          <el-table :data="rulesStore.availableOperators" style="width: 100%">
            <el-table-column prop="operator" label="操作符" width="120" />
            <el-table-column prop="name" label="名称" width="150" />
            <el-table-column prop="description" label="说明" />
            <el-table-column prop="value_type" label="值类型" width="120">
              <template #default="{ row }">
                <el-tag size="small">{{ row.value_type }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
        <el-tab-pane label="可用字段" name="fields">
          <el-table :data="rulesStore.availableFields" style="width: 100%">
            <el-table-column prop="field" label="字段名" width="180" />
            <el-table-column prop="name" label="显示名称" width="150" />
            <el-table-column prop="description" label="说明" />
            <el-table-column prop="type" label="数据类型" width="120">
              <template #default="{ row }">
                <el-tag size="small">{{ row.type }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
        <el-tab-pane label="可用动作" name="actions">
          <el-table :data="rulesStore.availableActions" style="width: 100%">
            <el-table-column prop="action" label="动作类型" width="180" />
            <el-table-column prop="name" label="名称" width="150" />
            <el-table-column prop="description" label="说明" />
            <el-table-column prop="parameters" label="参数说明">
              <template #default="{ row }">
                <span v-if="row.parameters && row.parameters.length > 0">
                  {{ row.parameters.map(p => `${p.name}: ${p.type}`).join(', ') }}
                </span>
                <span v-else style="color: #909399;">无参数</span>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-card class="rules-list-card">
      <template #header>
        <div class="card-header">
          <span>规则列表</span>
        </div>
      </template>
      <el-table
        :data="filteredRules"
        style="width: 100%"
        v-loading="rulesStore.loading"
        row-key="rule_id"
      >
        <el-table-column prop="rule_id" label="规则ID" width="140">
          <template #default="{ row }">
            <span class="id-text">{{ row.rule_id }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="name" label="规则名称" width="160">
          <template #default="{ row }">
            <strong>{{ row.name }}</strong>
          </template>
        </el-table-column>

        <el-table-column prop="behavior_type" label="行为类型" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ behaviorNameMap[row.behavior_type] || row.behavior_type }}</el-tag>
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

        <el-table-column prop="conditions" label="条件数" width="80" align="center">
          <template #default="{ row }">{{ row.conditions?.length || 0 }}</template>
        </el-table-column>

        <el-table-column prop="actions" label="动作数" width="80" align="center">
          <template #default="{ row }">{{ row.actions?.length || 0 }}</template>
        </el-table-column>

        <el-table-column prop="is_enabled" label="启用状态" width="100" align="center">
          <template #default="{ row }">
            <el-switch
              v-model="row.is_enabled"
              size="small"
              @change="(val) => handleToggleRule(row, val)"
            />
          </template>
        </el-table-column>

        <el-table-column prop="created_at" label="创建时间" width="160">
          <template #default="{ row }">
            <span class="time-text">{{ formatTime(row.created_at) }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="editRule(row)">编辑</el-button>
            <el-button type="danger" size="small" @click="deleteRule(row)">删除</el-button>
            <el-button type="success" size="small" @click="showEvaluateDialog(row)">评估测试</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="filteredRules.length"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <el-dialog
      v-model="ruleDialogVisible"
      :title="isEditing ? '编辑规则' : '新建规则'"
      width="800px"
      destroy-on-close
    >
      <el-form :model="ruleForm" :rules="formRules" ref="ruleFormRef" label-width="100px">
        <el-form-item label="规则名称" prop="name">
          <el-input v-model="ruleForm.name" placeholder="请输入规则名称" />
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="行为类型" prop="behavior_type">
              <el-select v-model="ruleForm.behavior_type" style="width: 100%;">
                <el-option label="追逐斗殴" value="fighting" />
                <el-option label="违规攀爬" value="climbing" />
                <el-option label="危险物品" value="weapon" />
                <el-option label="异常奔跑" value="running" />
                <el-option label="异常徘徊" value="loitering" />
                <el-option label="人群聚集" value="crowd" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="风险等级" prop="risk_level">
              <el-select v-model="ruleForm.risk_level" style="width: 100%;">
                <el-option label="低风险" :value="1" />
                <el-option label="中风险" :value="2" />
                <el-option label="高风险" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="启用状态" prop="is_enabled">
              <el-switch v-model="ruleForm.is_enabled" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">条件列表</el-divider>
        <div
          v-for="(condition, index) in ruleForm.conditions"
          :key="index"
          class="condition-row"
        >
          <el-select v-model="condition.field" placeholder="选择字段" style="width: 180px;">
            <el-option
              v-for="field in rulesStore.availableFields"
              :key="field.field"
              :label="field.name"
              :value="field.field"
            />
          </el-select>
          <el-select v-model="condition.operator" placeholder="选择操作符" style="width: 140px;">
            <el-option
              v-for="op in rulesStore.availableOperators"
              :key="op.operator"
              :label="op.name"
              :value="op.operator"
            />
          </el-select>
          <el-input v-model="condition.value" placeholder="输入值" style="width: 180px;" />
          <el-button
            type="danger"
            circle
            size="small"
            @click="removeCondition(index)"
            :disabled="ruleForm.conditions.length <= 1"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
        <el-button type="primary" size="small" plain @click="addCondition" style="margin-top: 8px;">
          <el-icon><Plus /></el-icon>
          添加条件
        </el-button>

        <el-divider content-position="left">动作列表</el-divider>
        <div
          v-for="(action, index) in ruleForm.actions"
          :key="index"
          class="action-row"
        >
          <el-select v-model="action.action_type" placeholder="选择动作" style="width: 200px;">
            <el-option
              v-for="act in rulesStore.availableActions"
              :key="act.action"
              :label="act.name"
              :value="act.action"
            />
          </el-select>
          <el-input
            v-model="action.parameters"
            placeholder="参数(JSON格式)"
            style="width: 300px;"
          />
          <el-button
            type="danger"
            circle
            size="small"
            @click="removeAction(index)"
            :disabled="ruleForm.actions.length <= 1"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
        <el-button type="primary" size="small" plain @click="addAction" style="margin-top: 8px;">
          <el-icon><Plus /></el-icon>
          添加动作
        </el-button>
      </el-form>
      <template #footer>
        <el-button @click="ruleDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveRule" :loading="rulesStore.loading">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="evaluateDialogVisible"
      :title="evaluateDialogTitle"
      width="700px"
      destroy-on-close
    >
      <el-tabs v-model="evaluateInputMode">
        <el-tab-pane label="JSON格式" name="json">
          <el-form label-width="100px">
            <el-form-item label="测试数据">
              <el-input
                v-model="evaluateDataJson"
                type="textarea"
                :rows="8"
                placeholder='请输入JSON格式的测试数据，例如: { "confidence": 0.9, "people_count": 5, "duration": 300 }'
              />
            </el-form-item>
          </el-form>
        </el-tab-pane>
        <el-tab-pane label="表单格式" name="form">
          <el-form label-width="120px">
            <el-form-item
              v-for="field in rulesStore.availableFields"
              :key="field.field"
              :label="field.name"
            >
              <el-input
                v-if="field.type === 'string'"
                v-model="evaluateDataForm[field.field]"
                :placeholder="`请输入${field.name}`"
              />
              <el-input-number
                v-else-if="field.type === 'number'"
                v-model="evaluateDataForm[field.field]"
                :placeholder="`请输入${field.name}`"
                style="width: 100%;"
              />
              <el-switch
                v-else-if="field.type === 'boolean'"
                v-model="evaluateDataForm[field.field]"
              />
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>

      <el-divider />

      <div class="evaluate-actions">
        <el-button type="primary" @click="runEvaluation" :loading="rulesStore.loading">
          <el-icon><VideoPlay /></el-icon>
          执行评估
        </el-button>
      </div>

      <div v-if="evaluationResult" class="evaluation-result">
        <el-divider content-position="left">评估结果</el-divider>
        <el-descriptions :column="1" border>
          <el-descriptions-item label="是否触发">
            <el-tag :type="evaluationResult.triggered ? 'success' : 'info'" size="large">
              {{ evaluationResult.triggered ? '已触发' : '未触发' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="匹配的条件">
            <div v-if="evaluationResult.matched_conditions && evaluationResult.matched_conditions.length > 0">
              <el-tag
                v-for="(cond, idx) in evaluationResult.matched_conditions"
                :key="idx"
                type="success"
                style="margin-right: 8px; margin-bottom: 4px;"
              >
                {{ cond.field }} {{ cond.operator }} {{ cond.value }}
              </el-tag>
            </div>
            <span v-else style="color: #909399;">无匹配条件</span>
          </el-descriptions-item>
          <el-descriptions-item label="执行的动作">
            <div v-if="evaluationResult.executed_actions && evaluationResult.executed_actions.length > 0">
              <el-tag
                v-for="(action, idx) in evaluationResult.executed_actions"
                :key="idx"
                type="warning"
                style="margin-right: 8px; margin-bottom: 4px;"
              >
                {{ action.action_type }}
              </el-tag>
            </div>
            <span v-else style="color: #909399;">无执行动作</span>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>

    <el-dialog
      v-model="batchEvaluateDialogVisible"
      title="批量评估"
      width="600px"
      destroy-on-close
    >
      <el-form label-width="100px">
        <el-form-item label="测试数据">
          <el-input
            v-model="batchEvaluateData"
            type="textarea"
            :rows="6"
            placeholder='请输入JSON格式的测试数据，例如: { "confidence": 0.9, "location": "大门入口" }'
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="batchEvaluateDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="runBatchEvaluation" :loading="rulesStore.loading">
          批量评估
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRulesStore } from '@/stores/rules'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, DataAnalysis, Search, Delete, VideoPlay } from '@element-plus/icons-vue'
import dayjs from 'dayjs'

const rulesStore = useRulesStore()

const currentPage = ref(1)
const pageSize = ref(10)
const activeMetadataTab = ref('operators')
const ruleFormRef = ref(null)

const filterForm = ref({
  behavior_type: null,
  is_enabled: null
})

const ruleDialogVisible = ref(false)
const isEditing = ref(false)
const ruleForm = ref({
  rule_id: '',
  name: '',
  behavior_type: 'fighting',
  risk_level: 2,
  is_enabled: true,
  conditions: [{ field: '', operator: '', value: '' }],
  actions: [{ action_type: '', parameters: '' }]
})

const formRules = {
  name: [{ required: true, message: '请输入规则名称', trigger: 'blur' }],
  behavior_type: [{ required: true, message: '请选择行为类型', trigger: 'change' }],
  risk_level: [{ required: true, message: '请选择风险等级', trigger: 'change' }]
}

const evaluateDialogVisible = ref(false)
const batchEvaluateDialogVisible = ref(false)
const evaluateInputMode = ref('json')
const currentEvaluateRule = ref(null)
const evaluateDataJson = ref('')
const evaluateDataForm = ref({})
const evaluationResult = ref(null)
const batchEvaluateData = ref('')

const evaluateDialogTitle = computed(() => {
  return currentEvaluateRule.value
    ? `评估测试 - ${currentEvaluateRule.value.name}`
    : '评估测试'
})

const behaviorNameMap = {
  fighting: '追逐斗殴',
  climbing: '违规攀爬',
  weapon: '危险物品',
  running: '异常奔跑',
  loitering: '异常徘徊',
  crowd: '人群聚集'
}

const filteredRules = computed(() => {
  let rules = rulesStore.rules

  if (filterForm.value.behavior_type !== null) {
    rules = rules.filter(r => r.behavior_type === filterForm.value.behavior_type)
  }

  if (filterForm.value.is_enabled !== null) {
    rules = rules.filter(r => r.is_enabled === filterForm.value.is_enabled)
  }

  return rules
})

const paginatedRules = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredRules.value.slice(start, end)
})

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
    behavior_type: null,
    is_enabled: null
  }
  currentPage.value = 1
}

async function refreshData() {
  await Promise.all([
    rulesStore.fetchRules(),
    rulesStore.fetchStatistics(),
    rulesStore.fetchOperators(),
    rulesStore.fetchFields(),
    rulesStore.fetchActions()
  ])
  ElMessage.success('已刷新')
}

function showCreateDialog() {
  isEditing.value = false
  ruleForm.value = {
    rule_id: '',
    name: '',
    behavior_type: 'fighting',
    risk_level: 2,
    is_enabled: true,
    conditions: [{ field: '', operator: '', value: '' }],
    actions: [{ action_type: '', parameters: '' }]
  }
  ruleDialogVisible.value = true
}

function editRule(row) {
  isEditing.value = true
  ruleForm.value = {
    rule_id: row.rule_id,
    name: row.name,
    behavior_type: row.behavior_type,
    risk_level: row.risk_level,
    is_enabled: row.is_enabled,
    conditions: row.conditions && row.conditions.length > 0
      ? [...row.conditions]
      : [{ field: '', operator: '', value: '' }],
    actions: row.actions && row.actions.length > 0
      ? row.actions.map(a => ({
          action_type: a.action_type,
          parameters: typeof a.parameters === 'object'
            ? JSON.stringify(a.parameters)
            : (a.parameters || '')
        }))
      : [{ action_type: '', parameters: '' }]
  }
  ruleDialogVisible.value = true
}

function addCondition() {
  ruleForm.value.conditions.push({ field: '', operator: '', value: '' })
}

function removeCondition(index) {
  if (ruleForm.value.conditions.length > 1) {
    ruleForm.value.conditions.splice(index, 1)
  }
}

function addAction() {
  ruleForm.value.actions.push({ action_type: '', parameters: '' })
}

function removeAction(index) {
  if (ruleForm.value.actions.length > 1) {
    ruleForm.value.actions.splice(index, 1)
  }
}

async function saveRule() {
  if (!ruleFormRef.value) return

  try {
    await ruleFormRef.value.validate()

    const ruleData = {
      name: ruleForm.value.name,
      behavior_type: ruleForm.value.behavior_type,
      risk_level: ruleForm.value.risk_level,
      is_enabled: ruleForm.value.is_enabled,
      conditions: ruleForm.value.conditions.filter(c => c.field && c.operator && c.value !== ''),
      actions: ruleForm.value.actions
        .filter(a => a.action_type)
        .map(a => ({
          action_type: a.action_type,
          parameters: a.parameters ? safeJsonParse(a.parameters) : {}
        }))
    }

    if (isEditing.value) {
      await rulesStore.updateRule(ruleForm.value.rule_id, ruleData)
      ElMessage.success('规则已更新')
    } else {
      await rulesStore.createRule(ruleData)
      ElMessage.success('规则已创建')
    }

    ruleDialogVisible.value = false
  } catch (error) {
    if (error !== false) {
      ElMessage.error('保存失败：' + (error.message || '未知错误'))
    }
  }
}

function safeJsonParse(str) {
  try {
    return JSON.parse(str)
  } catch {
    return str
  }
}

async function handleToggleRule(row, value) {
  try {
    await rulesStore.toggleRule(row.rule_id, value)
    ElMessage.success(value ? '已启用' : '已禁用')
  } catch (error) {
    row.is_enabled = !value
    ElMessage.error('操作失败：' + (error.message || '未知错误'))
  }
}

async function deleteRule(row) {
  try {
    await ElMessageBox.confirm(
      `确认删除规则"${row.name}"？此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    await rulesStore.deleteRule(row.rule_id)
    ElMessage.success('规则已删除')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败：' + (error.message || '未知错误'))
    }
  }
}

function showEvaluateDialog(row) {
  currentEvaluateRule.value = row
  evaluationResult.value = null
  evaluateDataJson.value = JSON.stringify(
    {
      confidence: 0.85,
      people_count: 3,
      duration: 120,
      location: '测试区域'
    },
    null,
    2
  )
  evaluateDataForm.value = {}
  evaluateDialogVisible.value = true
}

function showBatchEvaluateDialog() {
  batchEvaluateData.value = JSON.stringify(
    {
      confidence: 0.85,
      people_count: 5,
      duration: 180,
      location: '大门入口'
    },
    null,
    2
  )
  batchEvaluateDialogVisible.value = true
}

async function runEvaluation() {
  if (!currentEvaluateRule.value) return

  let testData
  try {
    if (evaluateInputMode.value === 'json') {
      testData = JSON.parse(evaluateDataJson.value)
    } else {
      testData = { ...evaluateDataForm.value }
    }
  } catch (error) {
    ElMessage.error('JSON格式错误，请检查输入')
    return
  }

  try {
    evaluationResult.value = await rulesStore.evaluateRule(
      currentEvaluateRule.value.rule_id,
      testData
    )
  } catch (error) {
    ElMessage.error('评估失败：' + (error.message || '未知错误'))
  }
}

async function runBatchEvaluation() {
  let testData
  try {
    testData = JSON.parse(batchEvaluateData.value)
  } catch (error) {
    ElMessage.error('JSON格式错误，请检查输入')
    return
  }

  try {
    const results = await rulesStore.evaluateRules(testData)
    const triggeredCount = results.filter(r => r.triggered).length
    ElMessage.success(
      `批量评估完成，共评估 ${results.length} 条规则，触发 ${triggeredCount} 条`
    )
    batchEvaluateDialogVisible.value = false
  } catch (error) {
    ElMessage.error('批量评估失败：' + (error.message || '未知错误'))
  }
}

function handleSizeChange(val) {
  pageSize.value = val
  currentPage.value = 1
}

function handleCurrentChange(val) {
  currentPage.value = val
}

onMounted(() => {
  rulesStore.fetchRules()
  rulesStore.fetchStatistics()
  rulesStore.fetchOperators()
  rulesStore.fetchFields()
  rulesStore.fetchActions()
})
</script>

<style scoped>
.rules-page {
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

.metadata-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.rules-list-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.id-text {
  font-family: 'Consolas', monospace;
  color: #6b7280;
  font-size: 12px;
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

.condition-row,
.action-row {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
  align-items: center;
}

.evaluate-actions {
  display: flex;
  justify-content: center;
  margin-bottom: 16px;
}

.evaluation-result {
  margin-top: 16px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  padding-top: 20px;
  border-top: 1px solid #f3f4f6;
  margin-top: 20px;
}
</style>
