import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'home',
    component: () => import('@/views/Home.vue'),
    meta: { title: '鱼类检测', icon: 'Aim' },
  },
  {
    path: '/records',
    name: 'records',
    component: () => import('@/views/Records.vue'),
    meta: { title: '检测记录', icon: 'Files' },
  },
  {
    path: '/stats',
    name: 'stats',
    component: () => import('@/views/Stats.vue'),
    meta: { title: '统计分析', icon: 'DataAnalysis' },
  },
  {
    path: '/model',
    name: 'model',
    component: () => import('@/views/Model.vue'),
    meta: { title: '模型信息', icon: 'Cpu' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.afterEach((to) => {
  document.title = to.meta?.title
    ? `${to.meta.title} - 鱼类目标检测与识别系统`
    : '基于 YOLOv8 的鱼类目标检测与识别系统'
})

export default router
