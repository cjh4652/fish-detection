<script setup>
import { computed, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { assetUrl, detectBatch, detectImage } from '@/api'

const activeTab = ref('single')

/* ------------------------------ 参数 ------------------------------ */
const params = reactive({ conf: 0.25, iou: 0.45 })

/* ------------------------------ 单图检测 ------------------------------ */
const fileList = ref([])
const uploading = ref(false)
const result = ref(null)
const originUrl = ref('')
const resultUrl = ref('')
const elapsed = ref(0)

const onFileChange = (uploadFile) => {
  fileList.value = uploadFile ? [uploadFile] : []
  result.value = null
  resultUrl.value = ''
  originUrl.value = uploadFile?.raw ? URL.createObjectURL(uploadFile.raw) : ''
}

const runDetect = async () => {
  const f = fileList.value[0]?.raw
  if (!f) {
    ElMessage.warning('请先选择一张鱼类图片')
    return
  }
  uploading.value = true
  const t0 = performance.now()
  try {
    const res = await detectImage(f, params.conf, params.iou)
    result.value = res
    resultUrl.value = assetUrl(res.record.result_path)
    elapsed.value = Math.round(performance.now() - t0)
    ElMessage.success(res.message)
  } catch {
    /* 拦截器已统一提示 */
  } finally {
    uploading.value = false
  }
}

/* ------------------------------ 批量检测 ------------------------------ */
const batchList = ref([])
const batchLoading = ref(false)
const batchResult = ref(null)

const onBatchChange = (file, list) => {
  batchList.value = list
}

const runBatch = async () => {
  if (!batchList.value.length) {
    ElMessage.warning('请先选择图片')
    return
  }
  batchLoading.value = true
  try {
    batchResult.value = await detectBatch(
      batchList.value.map((i) => i.raw),
      params.conf,
      params.iou,
    )
    ElMessage.success(batchResult.value.message)
  } catch {
    /* ignore */
  } finally {
    batchLoading.value = false
  }
}

const objects = computed(() => result.value?.record?.objects || [])
const summaryEntries = computed(() => Object.entries(result.value?.class_summary || {}))
</script>

<template>
  <div class="page">
    <h2 class="page-title">鱼类目标检测</h2>
    <p class="page-desc">
      上传鱼类（含水族生物）图片，调用 YOLOv8 检测模型完成目标定位与类别识别，
      结果自动写入数据库并生成可视化标注图。
    </p>

    <el-tabs v-model="activeTab" type="border-card">
      <!-- ======================= 单图检测 ======================= -->
      <el-tab-pane label="单图检测" name="single">
        <el-row :gutter="16">
          <!-- 左：参数与上传 -->
          <el-col :span="8">
            <el-card shadow="never" class="panel" body-style="padding:16px 18px">
              <div class="panel-title">① 上传图片</div>
              <el-upload
                drag
                :auto-upload="false"
                :show-file-list="false"
                accept="image/*"
                :on-change="onFileChange"
              >
                <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
                <div class="el-upload__text">拖拽图片到此处，或 <em>点击选择</em></div>
                <template #tip>
                  <div class="el-upload__tip">支持 jpg / jpeg / png / bmp / webp，单张不超过 20MB</div>
                </template>
              </el-upload>
              <div v-if="fileList.length" style="margin-top: 10px; font-size: 13px; color: var(--text-sub)">
                已选择：{{ fileList[0].name }}
              </div>

              <div class="panel-title" style="margin-top: 20px">② 推理参数</div>
              <el-form label-width="96px" label-position="left">
                <el-form-item label="置信度阈值">
                  <el-slider v-model="params.conf" :min="0.05" :max="0.95" :step="0.05" show-input
                             :show-input-controls="false" />
                </el-form-item>
                <el-form-item label="NMS IoU">
                  <el-slider v-model="params.iou" :min="0.1" :max="0.9" :step="0.05" show-input
                             :show-input-controls="false" />
                </el-form-item>
              </el-form>

              <el-button type="primary" size="large" style="width: 100%" :loading="uploading" @click="runDetect">
                <el-icon style="margin-right: 6px"><Aim /></el-icon>
                {{ uploading ? '模型推理中…' : '开始检测' }}
              </el-button>
            </el-card>
          </el-col>

          <!-- 中：图片对比 -->
          <el-col :span="9">
            <el-card shadow="never" class="panel" body-style="padding:16px 18px">
              <div class="panel-title">原图 / 检测结果对比</div>
              <div class="image-box">
                <el-image v-if="originUrl" :src="originUrl" fit="contain"
                          :preview-src-list="[originUrl]" style="max-height: 200px">
                </el-image>
                <div v-else class="empty-tip">尚未选择图片</div>
              </div>
              <div class="image-box" style="margin-top: 12px">
                <el-image v-if="resultUrl" :src="resultUrl" fit="contain"
                          :preview-src-list="[resultUrl]" style="max-height: 280px">
                </el-image>
                <div v-else class="empty-tip">
                  检测结果图将显示在这里<br />
                  <span style="font-size: 12px">（检测框颜色与类别一一对应）</span>
                </div>
              </div>
            </el-card>
          </el-col>

          <!-- 右：结果明细 -->
          <el-col :span="7">
            <el-card shadow="never" class="panel" body-style="padding:16px 18px">
              <div class="panel-title">检测结果</div>
              <template v-if="result">
                <el-descriptions :column="1" border size="small">
                  <el-descriptions-item label="检出目标数">
                    <b style="color: var(--brand-deep)">{{ result.record.total_objects }}</b> 个
                  </el-descriptions-item>
                  <el-descriptions-item label="涉及类别">{{ result.record.class_count }} 类</el-descriptions-item>
                  <el-descriptions-item label="平均置信度">
                    {{ (result.record.avg_confidence * 100).toFixed(1) }}%
                  </el-descriptions-item>
                  <el-descriptions-item label="最高置信度">
                    {{ (result.record.max_confidence * 100).toFixed(1) }}%
                  </el-descriptions-item>
                  <el-descriptions-item label="推理耗时">
                    {{ result.record.infer_time_ms }} ms
                  </el-descriptions-item>
                  <el-descriptions-item label="端到端耗时">{{ elapsed }} ms</el-descriptions-item>
                  <el-descriptions-item label="记录编号">#{{ result.record.id }}</el-descriptions-item>
                </el-descriptions>

                <div style="margin-top: 12px">
                  <el-tag v-for="[name, cnt] in summaryEntries" :key="name" type="primary"
                          effect="light" style="margin: 0 6px 6px 0">
                    {{ name }} × {{ cnt }}
                  </el-tag>
                </div>

                <div class="panel-title" style="margin-top: 16px">目标明细</div>
                <el-table :data="objects" size="small" max-height="240" border>
                  <el-table-column type="index" label="#" width="46" />
                  <el-table-column prop="class_name_cn" label="类别" width="70" />
                  <el-table-column label="置信度" width="120">
                    <template #default="{ row }">
                      {{ (row.confidence * 100).toFixed(1) }}%
                    </template>
                  </el-table-column>
                  <el-table-column label="边界框(x1,y1,x2,y2)">
                    <template #default="{ row }">
                      <span class="mono">
                        ({{ row.x1.toFixed(0) }},{{ row.y1.toFixed(0) }},{{ row.x2.toFixed(0) }},{{ row.y2.toFixed(0) }})
                      </span>
                    </template>
                  </el-table-column>
                </el-table>
              </template>
              <div v-else class="empty-tip">点击「开始检测」后显示结果</div>
            </el-card>
          </el-col>
        </el-row>
      </el-tab-pane>

      <!-- ======================= 批量检测 ======================= -->
      <el-tab-pane label="批量检测" name="batch">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-card shadow="never" class="panel" body-style="padding:16px 18px">
              <div class="panel-title">批量上传（最多 20 张）</div>
              <el-upload drag multiple :auto-upload="false" accept="image/*"
                         :on-change="onBatchChange" :file-list="batchList">
                <el-icon class="el-icon--upload"><Files /></el-icon>
                <div class="el-upload__text">拖拽多张图片到此处，或 <em>点击选择</em></div>
              </el-upload>
              <el-button type="primary" style="width: 100%; margin-top: 14px" :loading="batchLoading"
                         @click="runBatch">
                开始批量检测（{{ batchList.length }} 张）
              </el-button>
            </el-card>
          </el-col>
          <el-col :span="16">
            <el-card shadow="never" class="panel" body-style="padding:16px 18px">
              <div class="panel-title">批量检测汇总</div>
              <template v-if="batchResult">
                <el-alert :title="batchResult.message" type="success" :closable="false" show-icon
                          style="margin-bottom: 12px" />
                <el-table :data="batchResult.records" size="small" border max-height="420">
                  <el-table-column type="index" label="#" width="46" />
                  <el-table-column label="缩略图" width="90">
                    <template #default="{ row }">
                      <el-image :src="assetUrl(row.record.result_path)" fit="cover"
                                style="width: 60px; height: 60px; border-radius: 4px"
                                :preview-src-list="[assetUrl(row.record.result_path)]" />
                    </template>
                  </el-table-column>
                  <el-table-column label="文件名" show-overflow-tooltip>
                    <template #default="{ row }">{{ row.record.image_name }}</template>
                  </el-table-column>
                  <el-table-column label="目标数" width="80">
                    <template #default="{ row }">{{ row.record.total_objects }}</template>
                  </el-table-column>
                  <el-table-column label="类别数" width="80">
                    <template #default="{ row }">{{ row.record.class_count }}</template>
                  </el-table-column>
                  <el-table-column label="最高置信度" width="110">
                    <template #default="{ row }">
                      {{ (row.record.max_confidence * 100).toFixed(1) }}%
                    </template>
                  </el-table-column>
                  <el-table-column label="结果" width="80">
                    <template #default="{ row }">{{ row.message }}</template>
                  </el-table-column>
                </el-table>
              </template>
              <div v-else class="empty-tip">批量检测结果将汇总显示在这里</div>
            </el-card>
          </el-col>
        </el-row>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>
