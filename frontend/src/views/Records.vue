<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  assetUrl,
  clearRecords,
  deleteRecord,
  getRecordDetail,
  getRecords,
} from '@/api'

const loading = ref(false)
const rows = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  size: 10,
  keyword: '',
  class_name: '',
  min_conf: undefined,
})

const classOptions = [
  { label: '鱼类 fish', value: 'fish' },
  { label: '水母 jellyfish', value: 'jellyfish' },
  { label: '企鹅 penguin', value: 'penguin' },
  { label: '海鹦 puffin', value: 'puffin' },
  { label: '鲨鱼 shark', value: 'shark' },
  { label: '海星 starfish', value: 'starfish' },
  { label: '鳐鱼 stingray', value: 'stingray' },
]

const load = async () => {
  loading.value = true
  try {
    const res = await getRecords({
      page: query.page,
      size: query.size,
      keyword: query.keyword || undefined,
      class_name: query.class_name || undefined,
      min_conf: query.min_conf ?? undefined,
    })
    rows.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

const search = () => {
  query.page = 1
  load()
}

const resetQuery = () => {
  query.keyword = ''
  query.class_name = ''
  query.min_conf = undefined
  search()
}

/* ------------------------- 详情弹窗 ------------------------- */
const detailVisible = ref(false)
const detail = ref(null)

const openDetail = async (row) => {
  detail.value = await getRecordDetail(row.id)
  detailVisible.value = true
}

/* ------------------------- 删除 ------------------------- */
const remove = async (row) => {
  await ElMessageBox.confirm(`确认删除记录 #${row.id}（${row.image_name}）？`, '删除确认', {
    type: 'warning',
  })
  await deleteRecord(row.id)
  ElMessage.success('删除成功')
  load()
}

const removeAll = async () => {
  await ElMessageBox.confirm('确认清空全部检测记录？该操作不可恢复。', '危险操作', {
    type: 'error',
  })
  await clearRecords(false)
  ElMessage.success('已清空')
  load()
}

onMounted(load)
</script>

<template>
  <div class="page">
    <h2 class="page-title">检测记录管理</h2>
    <p class="page-desc">
      查看历史检测记录，支持按文件名模糊搜索、按检出类别与平均置信度筛选，并可查看单条记录的目标明细。
    </p>

    <el-card shadow="never" class="panel" body-style="padding:16px 18px">
      <el-form :inline="true" style="margin-bottom: 6px">
        <el-form-item label="文件名">
          <el-input v-model="query.keyword" placeholder="输入图片名关键字" clearable
                    style="width: 200px" @keyup.enter="search" />
        </el-form-item>
        <el-form-item label="检出类别">
          <el-select v-model="query.class_name" placeholder="全部类别" clearable style="width: 160px">
            <el-option v-for="c in classOptions" :key="c.value" :label="c.label" :value="c.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="最低平均置信度">
          <el-input-number v-model="query.min_conf" :min="0" :max="1" :step="0.1"
                           :controls="false" placeholder="0-1" style="width: 120px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search"><el-icon><Search /></el-icon>查询</el-button>
          <el-button @click="resetQuery">重置</el-button>
          <el-button type="danger" plain @click="removeAll">清空记录</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="rows" border stripe style="width: 100%">
        <el-table-column prop="id" label="ID" width="64" />
        <el-table-column label="结果图" width="90">
          <template #default="{ row }">
            <el-image :src="assetUrl(row.result_path)" fit="cover"
                      style="width: 60px; height: 60px; border-radius: 4px"
                      :preview-src-list="[assetUrl(row.result_path), assetUrl(row.image_path)]" />
          </template>
        </el-table-column>
        <el-table-column prop="image_name" label="图片文件名" show-overflow-tooltip min-width="220" />
        <el-table-column prop="total_objects" label="目标数" width="80" sortable />
        <el-table-column prop="class_count" label="类别数" width="80" />
        <el-table-column label="平均置信度" width="110" sortable prop="avg_confidence">
          <template #default="{ row }">{{ (row.avg_confidence * 100).toFixed(1) }}%</template>
        </el-table-column>
        <el-table-column label="推理耗时" width="100">
          <template #default="{ row }">{{ row.infer_time_ms }} ms</template>
        </el-table-column>
        <el-table-column prop="model_name" label="模型" width="120" />
        <el-table-column label="检测时间" width="170">
          <template #default="{ row }">{{ row.created_at?.replace('T', ' ').slice(0, 19) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDetail(row)">详情</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        style="margin-top: 16px; justify-content: flex-end"
        background
        layout="total, sizes, prev, pager, next, jumper"
        :total="total"
        v-model:current-page="query.page"
        v-model:page-size="query.size"
        :page-sizes="[10, 20, 50]"
        @current-change="load"
        @size-change="search"
      />
    </el-card>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="检测记录详情" width="820px">
      <template v-if="detail">
        <el-descriptions :column="3" border size="small" style="margin-bottom: 14px">
          <el-descriptions-item label="记录 ID">#{{ detail.id }}</el-descriptions-item>
          <el-descriptions-item label="图片名">{{ detail.image_name }}</el-descriptions-item>
          <el-descriptions-item label="模型">{{ detail.model_name }}</el-descriptions-item>
          <el-descriptions-item label="图片尺寸">
            {{ detail.image_width }} × {{ detail.image_height }}
          </el-descriptions-item>
          <el-descriptions-item label="检出目标">{{ detail.total_objects }} 个</el-descriptions-item>
          <el-descriptions-item label="推理耗时">{{ detail.infer_time_ms }} ms</el-descriptions-item>
          <el-descriptions-item label="平均置信度">
            {{ (detail.avg_confidence * 100).toFixed(1) }}%
          </el-descriptions-item>
          <el-descriptions-item label="最高置信度">
            {{ (detail.max_confidence * 100).toFixed(1) }}%
          </el-descriptions-item>
          <el-descriptions-item label="检测时间">
            {{ detail.created_at?.replace('T', ' ').slice(0, 19) }}
          </el-descriptions-item>
        </el-descriptions>

        <el-image :src="assetUrl(detail.result_path)" fit="contain"
                  style="width: 100%; max-height: 320px; background: #f7f9fc; border-radius: 6px"
                  :preview-src-list="[assetUrl(detail.result_path)]" />

        <el-table :data="detail.objects" size="small" border style="margin-top: 14px" max-height="260">
          <el-table-column type="index" label="#" width="46" />
          <el-table-column prop="class_name" label="类别(EN)" width="100" />
          <el-table-column prop="class_name_cn" label="类别(中文)" width="100" />
          <el-table-column label="置信度" width="100">
            <template #default="{ row }">{{ (row.confidence * 100).toFixed(1) }}%</template>
          </el-table-column>
          <el-table-column prop="x1" label="x1" width="70" />
          <el-table-column prop="y1" label="y1" width="70" />
          <el-table-column prop="x2" label="x2" width="70" />
          <el-table-column prop="y2" label="y2" width="70" />
          <el-table-column label="框尺寸">
            <template #default="{ row }">{{ row.width }} × {{ row.height }}</template>
          </el-table-column>
        </el-table>
      </template>
    </el-dialog>
  </div>
</template>
