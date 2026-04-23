<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { fetchProtectedFile } from '../api/files'
import { fetchTaskDetail } from '../api/tasks'
import EChartPanel from '../components/EChartPanel.vue'
import PanelCard from '../components/PanelCard.vue'
import { performTaskDeletion } from '../utils/taskActions'
import {
  chartPalette,
  formatCoordinateDisplay,
  formatDateTime,
  formatDirection,
  formatImageUrl,
  formatType,
  levelTagMap
} from '../utils/dicts'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const deleting = ref(false)
const detail = ref(null)
const imageBlobUrls = ref({})

const previewImages = computed(() =>
  (detail.value?.images || []).map((item) => imageSrc(item)).filter(Boolean)
)

const distributionEntries = computed(() =>
  (detail.value?.charts?.type_distribution || [])
    .filter((item) => Number(item.value) > 0)
    .map((item) => ({
      key: item.name,
      label: formatType(item.name),
      value: Number(item.value)
    }))
    .sort((a, b) => b.value - a.value)
)

const analysisSummary = computed(() => detail.value?.analysis_summary || {})
const areaTypeText = computed(() => analysisSummary.value.area_type || '未判定')
const targetCount = computed(() =>
  distributionEntries.value.reduce((sum, item) => sum + item.value, 0)
)
const typeCount = computed(() => distributionEntries.value.length)
const primaryTypeLabels = computed(() => distributionEntries.value.map((item) => item.label))

const typeOption = computed(() => ({
  tooltip: {
    trigger: 'item',
    backgroundColor: '#242b34',
    borderColor: '#313945',
    textStyle: { color: '#f5f7fa' }
  },
  legend: {
    bottom: 0,
    textStyle: { color: '#d6dde6' }
  },
  color: [chartPalette.bright, chartPalette.light, chartPalette.warning, chartPalette.danger],
  series: [
    {
      type: 'pie',
      radius: '72%',
      center: ['50%', '46%'],
      label: {
        color: '#d2ccc1',
        formatter: '{b}: {d}%'
      },
      labelLine: {
        lineStyle: { color: 'rgba(255,255,255,0.18)' }
      },
      data: distributionEntries.value.map((item) => ({
        name: item.label,
        value: item.value
      }))
    }
  ]
}))

const summaryBullets = computed(() => {
  const bullets = []
  const imageCount = detail.value?.images?.length || 0

  if (imageCount) {
    bullets.push(`本次任务共纳入 ${imageCount} 张夜景样本图片参与综合分析。`)
  }

  bullets.push(`本次任务检测地块类型：${areaTypeText.value}。`)

  if (targetCount.value > 0) {
    const topType = distributionEntries.value[0]
    bullets.push(`本次任务共识别到 ${targetCount.value} 个光源目标，其中 ${topType.label} 最为集中。`)
    bullets.push(`本次任务实际识别到 ${typeCount.value} 类光源类型：${primaryTypeLabels.value.join('、')}。`)
  } else {
    bullets.push('本次任务未识别到有效光源目标。')
    bullets.push('本次任务未识别到有效光源类型。')
  }

  bullets.push(
    detail.value?.blue_risk
      ? '检测结果提示存在蓝光风险，建议优先关注高亮广告面、上射光源与夜间色温控制。'
      : '当前样本未发现明显蓝光风险，可继续结合现场巡查确认局部高亮区域。'
  )

  if (detail.value?.level) {
    bullets.push(`综合评级结果为“${detail.value.level}”，可结合总得分与治理建议综合判断。`)
  }

  return bullets
})

async function loadDetail() {
  loading.value = true
  try {
    detail.value = await fetchTaskDetail(route.params.id)
    await loadProtectedImages()
  } finally {
    loading.value = false
  }
}

function revokeImageBlobUrls() {
  Object.values(imageBlobUrls.value).forEach((url) => {
    if (url) URL.revokeObjectURL(url)
  })
  imageBlobUrls.value = {}
}

async function loadProtectedImages() {
  revokeImageBlobUrls()
  const images = detail.value?.images || []
  if (!images.length) return

  const entries = await Promise.all(
    images.map(async (item) => {
      try {
        const blob = await fetchProtectedFile(item.file_url)
        return [item.id, URL.createObjectURL(blob)]
      } catch {
        return null
      }
    })
  )

  imageBlobUrls.value = Object.fromEntries(entries.filter(Boolean))
}

function imageSrc(item) {
  return imageBlobUrls.value[item.id] || formatImageUrl(item.file_url)
}

function goHistory() {
  router.push('/tasks/history')
}

async function handleDelete() {
  if (!detail.value || deleting.value) return

  deleting.value = true
  try {
    await performTaskDeletion(detail.value.id, {
      onSuccess: async () => {
        router.push('/tasks/history')
      }
    })
  } finally {
    deleting.value = false
  }
}

onMounted(loadDetail)
watch(() => route.params.id, loadDetail)
onBeforeUnmount(revokeImageBlobUrls)
</script>

<template>
  <div class="page-view" v-loading="loading">
    <div class="page-head">
      <div>
        <div class="page-title">检测报告</div>
        <div class="page-desc">汇总点位信息、识别摘要与治理建议。</div>
      </div>
      <div class="page-actions">
        <el-button @click="goHistory">返回历史记录</el-button>
        <el-popconfirm
          title="删除后将同时移除该任务的图片、报告和预警记录，确认继续吗？"
          confirm-button-text="确认删除"
          cancel-button-text="取消"
          @confirm="handleDelete"
        >
          <template #reference>
            <el-button class="danger-trigger" :loading="deleting">删除任务</el-button>
          </template>
        </el-popconfirm>
      </div>
    </div>

    <template v-if="detail">
      <div class="report-hero">
        <div class="report-hero__main">
          <div class="report-hero__kicker">任务编号 {{ detail.task_no }}</div>
          <div class="report-hero__title">{{ detail.location_name || '未命名点位' }}</div>
          <div class="report-hero__meta">
            <span>{{ formatCoordinateDisplay(detail.longitude, detail.latitude) }}</span>
            <span>创建时间 {{ formatDateTime(detail.created_at) }}</span>
            <span>地块类型 {{ areaTypeText }}</span>
            <span v-if="detail.remark">备注 {{ detail.remark }}</span>
          </div>
        </div>
      </div>

      <div class="metric-row">
        <div class="metric-box">
          <div class="metric-label">总得分</div>
          <div class="metric-value">{{ detail.total_score ?? '--' }}</div>
        </div>
        <div class="metric-box">
          <div class="metric-label">评级结果</div>
          <div class="metric-value">
            <el-tag size="large" :type="levelTagMap[detail.level] || 'info'">{{ detail.level || '-' }}</el-tag>
          </div>
        </div>
        <div class="metric-box">
          <div class="metric-label">蓝光风险</div>
          <div class="metric-value">{{ detail.blue_risk ? '存在风险' : '风险较低' }}</div>
        </div>
      </div>

      <PanelCard title="任务基本信息">
        <div class="brief-grid">
          <div class="brief-item">
            <span class="brief-item__label">任务编号</span>
            <span class="brief-item__value">{{ detail.task_no }}</span>
          </div>
          <div class="brief-item">
            <span class="brief-item__label">地点名称</span>
            <span class="brief-item__value">{{ detail.location_name || '-' }}</span>
          </div>
          <div class="brief-item">
            <span class="brief-item__label">经纬度</span>
            <span class="brief-item__value">{{ formatCoordinateDisplay(detail.longitude, detail.latitude) }}</span>
          </div>
          <div class="brief-item">
            <span class="brief-item__label">创建时间</span>
            <span class="brief-item__value">{{ formatDateTime(detail.created_at) }}</span>
          </div>
          <div class="brief-item">
            <span class="brief-item__label">地块类型</span>
            <span class="brief-item__value">{{ areaTypeText }}</span>
          </div>
          <div v-if="detail.remark" class="brief-item brief-item--wide">
            <span class="brief-item__label">备注</span>
            <span class="brief-item__value">{{ detail.remark }}</span>
          </div>
        </div>
      </PanelCard>

      <PanelCard title="图像样本预览">
        <div class="image-grid">
          <div v-for="item in detail.images" :key="item.id" class="image-card">
            <el-image
              :src="imageSrc(item)"
              fit="cover"
              class="image-card__media"
              :preview-src-list="previewImages"
            />
            <div class="image-caption">
              <span>{{ formatDirection(item.direction) }}</span>
              <span>{{ item.original_name }}</span>
            </div>
          </div>
        </div>
      </PanelCard>

      <PanelCard title="识别摘要">
        <div class="summary-layout">
          <div class="summary-overview">
            <div class="summary-highlight">
              <div class="summary-highlight__label">地块类型</div>
              <div class="summary-highlight__value">{{ areaTypeText }}</div>
            </div>
            <ul class="summary-bullets">
              <li v-for="item in summaryBullets" :key="item">{{ item }}</li>
            </ul>
          </div>

          <div class="summary-chart">
            <template v-if="distributionEntries.length">
              <EChartPanel :option="typeOption" />
            </template>
            <div v-else class="summary-empty">未识别到有效光源类型</div>
          </div>
        </div>
      </PanelCard>

      <PanelCard title="治理建议">
        <ul class="info-list">
          <li v-for="item in detail.suggestions" :key="item">{{ item }}</li>
        </ul>
      </PanelCard>
    </template>
  </div>
</template>

<style scoped>
.report-hero {
  padding: 28px;
  border-radius: 26px;
  background: linear-gradient(180deg, rgba(14, 19, 26, 0.84) 0%, rgba(10, 13, 18, 0.9) 100%);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: var(--shadow-main);
}

.report-hero__kicker {
  color: var(--text-muted);
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.report-hero__title {
  margin-top: 12px;
  font-size: 34px;
  font-weight: 700;
}

.report-hero__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 18px;
  margin-top: 16px;
  color: var(--text-sub);
  font-size: 14px;
}

.brief-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}

.brief-item {
  display: grid;
  gap: 8px;
  padding: 18px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.brief-item--wide {
  grid-column: 1 / -1;
}

.brief-item__label {
  color: var(--text-muted);
  font-size: 12px;
}

.brief-item__value {
  color: var(--text-main);
  font-size: 15px;
  line-height: 1.8;
}

.summary-layout {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 18px;
  align-items: stretch;
}

.summary-overview {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.summary-highlight {
  padding: 18px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.summary-highlight__label {
  color: var(--text-muted);
  font-size: 12px;
}

.summary-highlight__value {
  margin-top: 8px;
  color: var(--text-main);
  font-size: 24px;
  font-weight: 700;
}

.summary-bullets {
  margin: 0;
  padding-left: 20px;
  color: var(--text-sub);
  line-height: 1.9;
}

.summary-bullets li + li {
  margin-top: 10px;
}

.summary-chart {
  min-height: 360px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.summary-empty {
  color: var(--text-muted);
  font-size: 14px;
}

@media (max-width: 960px) {
  .brief-grid,
  .summary-layout {
    grid-template-columns: 1fr;
  }

  .brief-item--wide {
    grid-column: auto;
  }
}
</style>
