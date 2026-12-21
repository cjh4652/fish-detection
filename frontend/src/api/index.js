/**
 * Axios 请求封装
 * ==============
 * 统一后端基地址、超时时间与错误提示，供各页面直接调用。
 * 后端已开启 CORS，前端开发服务器（5173）可直接跨域访问 8000 端口。
 */
import axios from 'axios'
import { ElMessage } from 'element-plus'

export const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'

const request = axios.create({
  baseURL: `${API_BASE}/api`,
  timeout: 120000, // 模型推理较慢，超时时间放宽到 2 分钟
})

// 请求拦截器：可在此统一附加 token（本项目暂不需要）
request.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error),
)

// 响应拦截器：统一抽取 data，统一错误提示
request.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const detail = error?.response?.data?.detail || error.message || '请求失败'
    ElMessage.error(`接口调用失败：${detail}`)
    return Promise.reject(error)
  },
)

/** 把后端返回的相对路径（/static/...）拼成完整可访问 URL */
export function assetUrl(path) {
  if (!path) return ''
  return path.startsWith('http') ? path : `${API_BASE}${path}`
}

/* ------------------------------- 系统 ------------------------------- */
export const getHealth = () => request.get('/health')
export const getSystemInfo = () => request.get('/info')

/* ------------------------------- 检测 ------------------------------- */
export function detectImage(file, conf = 0.25, iou = 0.45, onProgress) {
  const form = new FormData()
  form.append('file', file)
  form.append('conf', conf)
  form.append('iou', iou)
  return request.post('/detection/image', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: onProgress,
  })
}

export function detectBatch(files, conf = 0.25, iou = 0.45) {
  const form = new FormData()
  files.forEach((f) => form.append('files', f))
  form.append('conf', conf)
  form.append('iou', iou)
  return request.post('/detection/batch', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export const getEngineStatus = () => request.get('/detection/engine')

/* ------------------------------- 记录 ------------------------------- */
export const getRecords = (params) => request.get('/records', { params })
export const getRecordDetail = (id) => request.get(`/records/${id}`)
export const deleteRecord = (id) => request.delete(`/records/${id}`)
export const clearRecords = (alsoFiles = false) =>
  request.delete('/records', { params: { also_files: alsoFiles } })

/* ------------------------------- 统计 ------------------------------- */
export const getSummary = () => request.get('/stats/summary')
export const getClassStats = () => request.get('/stats/classes')
export const getTrend = (days = 7) => request.get('/stats/trend', { params: { days } })
export const getConfidenceDist = () => request.get('/stats/confidence')

/* ------------------------------- 模型 ------------------------------- */
export const getModelInfo = () => request.get('/model/info')
export const getModelClasses = () => request.get('/model/classes')
export const getModelMetrics = () => request.get('/model/metrics')

export default request
