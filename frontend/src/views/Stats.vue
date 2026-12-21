<script setup>
import { onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import * as echarts from 'echarts'
import {
  getClassStats,
  getConfidenceDist,
  getSummary,
  getTrend,
} from '@/api'

const summary = ref({})
const classStats = ref([])
const loading = ref(false)
const trendDays = ref(7)

const pieRef = ref(null)
const barRef = ref(null)
const lineRef = ref(null)
const confRef = ref(null)
const charts = shallowRef([])

const initChart = (el) => {
  const c = echarts.init(el)
  charts.value.push(c)
  return c
}

const renderPie = (data) => {
  initChart(pieRef.value).setOption({
    title: { text: '各类别检出数量占比', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'item', formatter: '{b}: {c} 个 ({d}%)' },
    legend: { bottom: 0, itemWidth: 12, itemHeight: 12, textStyle: { fontSize: 12 } },
    series: [{
      type: 'pie',
      radius: ['38%', '62%'],
      center: ['50%', '48%'],
      itemStyle: { borderColor: '#fff', borderWidth: 2 },
      label: { formatter: '{b}\n{c} 个', fontSize: 12 },
      data: data.map((d) => ({
        name: d.class_name_cn,
        value: d.count,
        itemStyle: { color: d.color },
      })),
    }],
  })
}

const renderBar = (data) => {
  initChart(barRef.value).setOption({
    title: { text: '各类别平均置信度', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis', valueFormatter: (v) => `${(v * 100).toFixed(1)}%` },
    grid: { left: 60, right: 24, top: 50, bottom: 40 },
    xAxis: { type: 'category', data: data.map((d) => d.class_name_cn), axisLabel: { fontSize: 12 } },
    yAxis: { type: 'value', max: 1, axisLabel: { formatter: (v) => `${v * 100}%` } },
    series: [{
      type: 'bar',
      barWidth: '46%',
      label: {
        show: true, position: 'top', fontSize: 11,
        formatter: (p) => `${(p.value * 100).toFixed(1)}%`,
      },
      data: data.map((d) => ({
        value: d.avg_confidence,
        itemStyle: { color: d.color, borderRadius: [4, 4, 0, 0] },
      })),
    }],
  })
}

const renderLine = (data) => {
  initChart(lineRef.value).setOption({
    title: { text: `最近 ${trendDays.value} 天检测趋势`, left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0, data: ['检测次数', '检出目标数'] },
    grid: { left: 50, right: 30, top: 50, bottom: 56 },
    xAxis: { type: 'category', boundaryGap: false, data: data.map((d) => d.date.slice(5)) },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      {
        name: '检测次数', type: 'line', smooth: true, symbolSize: 7,
        areaStyle: { opacity: 0.15 }, itemStyle: { color: '#2E86DE' },
        data: data.map((d) => d.records),
      },
      {
        name: '检出目标数', type: 'line', smooth: true, symbolSize: 7,
        areaStyle: { opacity: 0.12 }, itemStyle: { color: '#FC5C65' },
        data: data.map((d) => d.objects),
      },
    ],
  })
}

const renderConf = (data) => {
  initChart(confRef.value).setOption({
    title: { text: '检测框置信度分布', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    grid: { left: 50, right: 24, top: 50, bottom: 46 },
    xAxis: {
      type: 'category',
      data: data.map((d) => d.range),
      axisLabel: { fontSize: 11, rotate: 30 },
    },
    yAxis: { type: 'value', minInterval: 1 },
    series: [{
      type: 'bar',
      barWidth: '55%',
      itemStyle: { color: '#45AAF2', borderRadius: [4, 4, 0, 0] },
      data: data.map((d) => d.count),
    }],
  })
}

const load = async () => {
  loading.value = true
  charts.value.forEach((c) => c.dispose())
  charts.value = []
  try {
    const [s, cls, tr, cf] = await Promise.all([
      getSummary(),
      getClassStats(),
      getTrend(trendDays.value),
      getConfidenceDist(),
    ])
    summary.value = s
    classStats.value = cls
    if (cls.length) {
      renderPie(cls)
      renderBar(cls)
    }
    renderLine(tr)
    renderConf(cf)
  } finally {
    loading.value = false
  }
}

const onResize = () => charts.value.forEach((c) => c.resize())

onMounted(() => {
  load()
  window.addEventListener('resize', onResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
  charts.value.forEach((c) => c.dispose())
})
</script>

<template>
  <div class="page" v-loading="loading">
    <h2 class="page-title">统计分析</h2>
    <p class="page-desc">
      基于数据库中的检测记录与目标明细做聚合分析，用于观察模型的实际使用情况与识别质量分布。
    </p>

    <el-row :gutter="14">
      <el-col :span="4">
        <div class="stat-card">
          <div class="label">检测记录总数</div>
          <div class="value">{{ summary.total_records ?? 0 }}<small>条</small></div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="label">累计检出目标</div>
          <div class="value">{{ summary.total_objects ?? 0 }}<small>个</small></div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="label">单图平均目标数</div>
          <div class="value">{{ summary.avg_objects ?? 0 }}<small>个</small></div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="label">平均置信度</div>
          <div class="value">{{ ((summary.avg_confidence ?? 0) * 100).toFixed(1) }}<small>%</small></div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="label">平均推理耗时</div>
          <div class="value">{{ summary.avg_infer_time_ms ?? 0 }}<small>ms</small></div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="stat-card">
          <div class="label">今日检测量</div>
          <div class="value">{{ summary.today_records ?? 0 }}<small>条</small></div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="12">
        <el-card shadow="never" class="panel" body-style="padding:14px 16px">
          <div ref="pieRef" style="height: 320px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="never" class="panel" body-style="padding:14px 16px">
          <div ref="barRef" style="height: 320px"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="14">
        <el-card shadow="never" class="panel" body-style="padding:14px 16px">
          <div style="display: flex; justify-content: flex-end; margin-bottom: -8px">
            <el-radio-group v-model="trendDays" size="small" @change="load">
              <el-radio-button :value="7">近 7 天</el-radio-button>
              <el-radio-button :value="14">近 14 天</el-radio-button>
              <el-radio-button :value="30">近 30 天</el-radio-button>
            </el-radio-group>
          </div>
          <div ref="lineRef" style="height: 320px"></div>
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card shadow="never" class="panel" body-style="padding:14px 16px">
          <div ref="confRef" style="height: 320px"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="panel" body-style="padding:14px 16px" style="margin-top: 16px">
      <div class="panel-title">类别明细统计</div>
      <el-table :data="classStats" border stripe size="small">
        <el-table-column prop="class_name" label="类别(EN)" width="140" />
        <el-table-column prop="class_name_cn" label="类别(中文)" width="120" />
        <el-table-column prop="count" label="检出数量" width="120" sortable />
        <el-table-column label="占比" width="220">
          <template #default="{ row }">
            <el-progress :percentage="+(row.ratio * 100).toFixed(1)" :stroke-width="14" />
          </template>
        </el-table-column>
        <el-table-column label="平均置信度">
          <template #default="{ row }">{{ (row.avg_confidence * 100).toFixed(1) }}%</template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>
