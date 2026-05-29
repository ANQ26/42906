<template>
  <el-config-provider :locale="zhCn">
    <div class="app-container">
      <el-container class="main-container">
        <el-aside width="220px" class="sidebar">
          <div class="logo">
            <el-icon :size="28" color="#409EFF"><VideoCamera /></el-icon>
            <span class="logo-text">校园安全监控</span>
          </div>
          
          <el-menu
            :default-active="activeMenu"
            class="sidebar-menu"
            background-color="#1f2937"
            text-color="#9ca3af"
            active-text-color="#409EFF"
            router
          >
            <el-menu-item index="/dashboard">
              <el-icon><DataAnalysis /></el-icon>
              <span>数据概览</span>
            </el-menu-item>
            
            <el-menu-item index="/monitor">
              <el-icon><Monitor /></el-icon>
              <span>实时监控</span>
            </el-menu-item>
            
            <el-menu-item index="/alerts">
              <el-icon><Warning /></el-icon>
              <span>告警管理</span>
              <el-badge :value="unacknowledgedCount" :max="99" class="alert-badge" />
            </el-menu-item>
            
            <el-menu-item index="/history">
              <el-icon><Clock /></el-icon>
              <span>历史记录</span>
            </el-menu-item>

            <el-menu-item index="/tracking">
              <el-icon><Position /></el-icon>
              <span>人员追踪</span>
            </el-menu-item>

            <el-menu-item index="/prediction">
              <el-icon><TrendCharts /></el-icon>
              <span>时序预测</span>
            </el-menu-item>

            <el-menu-item index="/emergency">
              <el-icon><AlarmClock /></el-icon>
              <span>应急联动</span>
            </el-menu-item>

            <el-menu-item index="/rules">
              <el-icon><Setting /></el-icon>
              <span>规则配置</span>
            </el-menu-item>

            <el-menu-item index="/push">
              <el-icon><ChatDotRound /></el-icon>
              <span>移动推送</span>
            </el-menu-item>
          </el-menu>
        </el-aside>
        
        <el-main class="main-content">
          <router-view />
        </el-main>
      </el-container>
      
      <AlertNotification />
    </div>
  </el-config-provider>
</template>

<script setup>
import { computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAlertStore } from '@/stores/alert'
import { useWebSocketStore } from '@/stores/websocket'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'
import AlertNotification from '@/components/AlertNotification.vue'
import {
  VideoCamera,
  DataAnalysis,
  Monitor,
  Warning,
  Clock,
  Position,
  TrendCharts,
  AlarmClock,
  Setting,
  ChatDotRound
} from '@element-plus/icons-vue'

const route = useRoute()
const alertStore = useAlertStore()
const websocketStore = useWebSocketStore()

const activeMenu = computed(() => route.path)

const unacknowledgedCount = computed(() => alertStore.unacknowledgedCount)

onMounted(() => {
  websocketStore.connect()
  alertStore.fetchAlerts({ limit: 20 })
  alertStore.fetchStatistics()
})

onUnmounted(() => {
  websocketStore.disconnect()
})
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body {
  height: 100%;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Arial, sans-serif;
}

#app {
  height: 100%;
}

.app-container {
  height: 100%;
}

.main-container {
  height: 100%;
}

.sidebar {
  background-color: #1f2937;
  display: flex;
  flex-direction: column;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  border-bottom: 1px solid #374151;
}

.logo-text {
  margin-left: 12px;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
}

.sidebar-menu {
  border-right: none;
  flex: 1;
}

.sidebar-menu .el-menu-item {
  height: 50px;
  line-height: 50px;
}

.main-content {
  background-color: #f3f4f6;
  padding: 20px;
  overflow-y: auto;
}

.alert-badge {
  margin-left: 8px;
}
</style>
