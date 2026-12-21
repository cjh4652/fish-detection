<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { getHealth } from '@/api'

const route = useRoute()
const health = ref({ status: '...', model_loaded: false })

const activeMenu = computed(() => route.path)
const online = computed(() => health.value.status === 'ok')

onMounted(async () => {
  try {
    health.value = await getHealth()
  } catch {
    health.value = { status: 'down', model_loaded: false }
  }
})
</script>

<template>
  <el-container style="height: 100%">
    <el-header class="app-header" height="60px">
      <div class="logo">
        <span class="dot"></span>
        基于 YOLOv8 的鱼类目标检测与识别系统
      </div>
      <div class="meta">
        <el-tag :type="online ? 'success' : 'danger'" effect="dark" size="small" round>
          {{ online ? '后端服务在线' : '后端服务离线' }}
        </el-tag>
        <span style="margin-left: 14px">模型：YOLOv8n · 数据集：Aquarium（7 类）</span>
        <span style="margin-left: 14px">成嘉辉 / 20230817106 / 23智科1班</span>
      </div>
    </el-header>

    <el-container>
      <el-aside width="196px" class="app-aside">
        <el-menu :default-active="activeMenu" router style="border-right: none">
          <el-menu-item index="/">
            <el-icon><Aim /></el-icon>
            <span>鱼类检测</span>
          </el-menu-item>
          <el-menu-item index="/records">
            <el-icon><Files /></el-icon>
            <span>检测记录</span>
          </el-menu-item>
          <el-menu-item index="/stats">
            <el-icon><DataAnalysis /></el-icon>
            <span>统计分析</span>
          </el-menu-item>
          <el-menu-item index="/model">
            <el-icon><Cpu /></el-icon>
            <span>模型信息</span>
          </el-menu-item>
        </el-menu>

        <div style="padding: 14px 16px; border-top: 1px solid var(--border); margin-top: 8px">
          <div style="font-size: 12px; color: var(--text-sub); line-height: 1.9">
            <div>推理引擎：{{ health.model_loaded ? '已加载' : '未加载' }}</div>
            <div>接口基址：127.0.0.1:8000</div>
            <div>接口文档：<a href="http://127.0.0.1:8000/docs" target="_blank">/docs</a></div>
          </div>
        </div>
      </el-aside>

      <el-main style="padding: 0; background: var(--bg)">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>
