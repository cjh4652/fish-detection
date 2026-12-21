<script setup>
import { onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import * as echarts from 'echarts'
import { getModelClasses, getModelInfo, getModelMetrics } from '@/api'

const info = ref(null)
const classes = ref([])
const curveRef = ref(null)
const lossRef = ref(null)
const charts = shallowRef([])

const initChart = (el) => {
  const c = echarts.init(el)
  charts.value.push(c)
  return c
}

const renderLoss = (d) => {
  const s = d.series
  initChart(lossRef.value).setOption({
    title: { text: '训练 / 验证损失曲线', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0, data: ['train/box_loss', 'val/box_loss', 'train/cls_loss', 'val/cls_loss'] },
    grid: { left: 56, right: 28, top: 50, bottom: 60 },
    xAxis: { type: 'category', name: 'epoch', data: d.epochs },
    yAxis: { type: 'value', name: 'loss' },
    series: [
      { name: 'train/box_loss', type: 'line', smooth: true, showSymbol: false, itemStyle: { color: '#2E86DE' }, data: s.train_box_loss },
      { name: 'val/box_loss', type: 'line', smooth: true, showSymbol: false, itemStyle: { color: '#45AAF2' }, data: s.val_box_loss },
      { name: 'train/cls_loss', type: 'line', smooth: true, showSymbol: false, itemStyle: { color: '#FC5C65' }, data: s.train_cls_loss },
      { name: 'val/cls_loss', type: 'line', smooth: true, showSymbol: false, itemStyle: { color: '#FD9644' }, data: s.val_cls_loss },
    ],
  })
}

const renderMetric = (d) => {
  const s = d.series
  initChart(curveRef.value).setOption({
    title: { text: '验证集 mAP / 精确率 / 召回率曲线', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis', valueFormatter: (v) => (v == null ? '-' : (+v).toFixed(4)) },
    legend: { bottom: 0, data: ['precision', 'recall', 'mAP@0.5', 'mAP@0.5:0.95'] },
    grid: { left: 56, right: 28, top: 50, bottom: 60 },
    xAxis: { type: 'category', name: 'epoch', data: d.epochs },
    yAxis: { type: 'value', min: 0, max: 1 },
    series: [
      { name: 'precision', type: 'line', smooth: true, showSymbol: false, itemStyle: { color: '#26DE81' }, data: s.precision },
      { name: 'recall', type: 'line', smooth: true, showSymbol: false, itemStyle: { color: '#F7B731' }, data: s.recall },
      { name: 'mAP@0.5', type: 'line', smooth: true, showSymbol: false, lineStyle: { width: 3 }, itemStyle: { color: '#2E86DE' }, data: s.map50 },
      { name: 'mAP@0.5:0.95', type: 'line', smooth: true, showSymbol: false, itemStyle: { color: '#A55EEA' }, data: s.map50_95 },
    ],
  })
}

const load = async () => {
  const [i, c, m] = await Promise.all([getModelInfo(), getModelClasses(), getModelMetrics()])
  info.value = i
  classes.value = c
  if (m.available && m.epochs.length) {
    renderLoss(m)
    renderMetric(m)
  }
}

const onResize = () => charts.value.forEach((c) => c.resize())

/** 训练指标保留 4 位小数展示 */
const fmt = (v) => (v === null || v === undefined ? '-' : Number(v).toFixed(4))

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
  <div class="page">
    <h2 class="page-title">模型信息</h2>
    <p class="page-desc">
      展示当前启用的检测权重、类别体系、训练数据集信息与训练过程指标曲线。
    </p>

    <el-row :gutter="16">
      <el-col :span="9">
        <el-card shadow="never" class="panel" body-style="padding:16px 18px">
          <div class="panel-title">模型与权重</div>
          <el-descriptions v-if="info" :column="1" border size="small" label-width="96px">
            <el-descriptions-item label="模型名称">{{ info.model_name }}</el-descriptions-item>
            <el-descriptions-item label="网络结构">{{ info.arch }}</el-descriptions-item>
            <el-descriptions-item label="推理设备">{{ info.device }}</el-descriptions-item>
            <el-descriptions-item label="推理尺寸">{{ info.imgsz }} × {{ info.imgsz }}</el-descriptions-item>
            <el-descriptions-item label="权重大小">{{ info.weights_size_mb }} MB</el-descriptions-item>
            <el-descriptions-item label="权重路径">
              <span class="mono" style="word-break: break-all">{{ info.weights_path }}</span>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :span="15">
        <el-card shadow="never" class="panel" body-style="padding:16px 18px">
          <div class="panel-title">类别字典（7 类）</div>
          <el-table :data="classes" border stripe size="small">
            <el-table-column prop="class_id" label="索引" width="60" />
            <el-table-column prop="name_en" label="类别(EN)" width="100" />
            <el-table-column prop="name_cn" label="中文" width="80" />
            <el-table-column prop="category" label="生物大类" width="100" />
            <el-table-column prop="description" label="说明" show-overflow-tooltip />
          </el-table>
        </el-card>

        <el-card v-if="info?.metrics" shadow="never" class="panel" body-style="padding:16px 18px">
          <div class="panel-title">训练评估指标（最佳权重）</div>
          <el-row :gutter="12">
            <el-col :span="6">
              <div class="stat-card">
                <div class="label">mAP@0.5</div>
                <div class="value">{{ fmt(info.metrics.map50) }}</div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-card">
                <div class="label">mAP@0.5:0.95</div>
                <div class="value">{{ fmt(info.metrics.map50_95) }}</div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-card">
                <div class="label">Precision</div>
                <div class="value">{{ fmt(info.metrics.precision) }}</div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-card">
                <div class="label">Recall</div>
                <div class="value">{{ fmt(info.metrics.recall) }}</div>
              </div>
            </el-col>
          </el-row>
          <div style="margin-top: 10px; font-size: 13px; color: var(--text-sub)">
            训练轮数：{{ info.metrics.epochs }} · 批大小：{{ info.metrics.batch }} ·
            备注：{{ info.metrics.remark }}
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card v-if="info" shadow="never" class="panel" body-style="padding:16px 18px">
      <div class="panel-title">训练数据集</div>
      <el-descriptions :column="4" border size="small" label-width="92px">
        <el-descriptions-item label="数据集名称">{{ info.dataset.name }}</el-descriptions-item>
        <el-descriptions-item label="数据来源">{{ info.dataset.source }}</el-descriptions-item>
        <el-descriptions-item label="训练集">{{ info.dataset.train_images }} 张</el-descriptions-item>
        <el-descriptions-item label="验证集">{{ info.dataset.val_images }} 张</el-descriptions-item>
        <el-descriptions-item label="测试集">{{ info.dataset.test_images }} 张</el-descriptions-item>
        <el-descriptions-item label="标注框总数">{{ info.dataset.total_boxes }} 个</el-descriptions-item>
        <el-descriptions-item label="类别数">{{ info.dataset.classes }} 类</el-descriptions-item>
        <el-descriptions-item label="许可协议">{{ info.dataset.license }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="12">
        <el-card shadow="never" class="panel" body-style="padding:14px 16px">
          <div ref="lossRef" style="height: 330px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="never" class="panel" body-style="padding:14px 16px">
          <div ref="curveRef" style="height: 330px"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>
