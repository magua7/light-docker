export const BRAND_FULL_NAME = '净光物联城市光污染多模态感知监测与智能评级系统'
export const BRAND_SHORT_NAME = '净光物联'
export const BRAND_NAV_NAME = '城市光污染监测'
export const BRAND_FORMAL_NAME = '城市光污染多模态感知监测与智能评级系统'
export const BRAND_SLOGAN = '少一分多余光亮，多一分星空浪漫'

export const analysisDirections = ['east', 'south', 'west', 'north']

export const directionMap = {
  east: '图片1',
  south: '图片2',
  west: '图片3',
  north: '图片4'
}

export const imageSlotOptions = analysisDirections.map((key) => ({
  key,
  title: directionMap[key]
}))

export const typeMap = {
  ad_light: '广告光源',
  up_light: '上射光源',
  move_light: '动态光源',
  stay_light: '静态光源'
}

export const levelTagMap = {
  优: 'success',
  良: 'info',
  中: 'warning',
  较差: 'danger',
  差: 'danger'
}

export const levelColorMap = {
  优: '#6d9776',
  良: '#8f9cac',
  中: '#c29b63',
  较差: '#bb735c',
  差: '#944d44'
}

export const chartPalette = {
  bright: '#f5f7fa',
  light: '#d6dde6',
  mid: '#8f9cac',
  muted: '#707b88',
  warning: '#c29b63',
  danger: '#bb735c',
  success: '#6d9776'
}

export const coordinateInputPattern = /^-?\d+\.\d{4}$/

const SHANGHAI_TIMEZONE = 'Asia/Shanghai'

export function buildDocumentTitle(pageTitle = '') {
  return pageTitle ? `${pageTitle} - ${BRAND_FULL_NAME}` : BRAND_FULL_NAME
}

export function formatDirection(value) {
  if (typeof value === 'string') {
    const matched = value.match(/^image[_-]?(\d+)$/i)
    if (matched) {
      return `图片${matched[1]}`
    }
  }
  return directionMap[value] || value || '-'
}

export function formatType(value) {
  return typeMap[value] || value || '-'
}

function parseServerDateTime(value) {
  if (!value) return null
  if (value instanceof Date) return value

  const raw = String(value).trim()
  if (!raw) return null

  let normalized = raw
  const hasTimezone = /([zZ]|[+-]\d{2}:\d{2})$/.test(raw)

  if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(raw)) {
    normalized = raw.replace(' ', 'T')
  }

  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$/.test(normalized) && !hasTimezone) {
    normalized = `${normalized}Z`
  }

  const date = new Date(normalized)
  if (Number.isNaN(date.getTime())) return null
  return date
}

export function formatDateTime(value) {
  const date = parseServerDateTime(value)
  if (!date) return value || '-'

  const formatter = new Intl.DateTimeFormat('zh-CN', {
    timeZone: SHANGHAI_TIMEZONE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  })

  const parts = Object.fromEntries(formatter.formatToParts(date).map((part) => [part.type, part.value]))
  return `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute}:${parts.second}`
}

export function formatImageUrl(path) {
  if (!path) return ''
  if (path.startsWith('http')) return path
  return path
}

export function formatCoordinate(longitude, latitude) {
  if (longitude == null || latitude == null) return '-'
  const lon = Number(longitude)
  const lat = Number(latitude)
  if (!Number.isFinite(lon) || !Number.isFinite(lat)) return '-'
  return `${lon.toFixed(4)}, ${lat.toFixed(4)}`
}

export function formatCoordinateDisplay(longitude, latitude, options = {}) {
  if (longitude == null || latitude == null) return '-'
  const lon = Number(longitude)
  const lat = Number(latitude)
  if (!Number.isFinite(lon) || !Number.isFinite(lat)) return '-'
  const lonSuffix = lon >= 0 ? 'E' : 'W'
  const latSuffix = lat >= 0 ? 'N' : 'S'
  if (options.compact) {
    return `${Math.abs(lon).toFixed(4)}${lonSuffix} / ${Math.abs(lat).toFixed(4)}${latSuffix}`
  }
  return `经度 ${Math.abs(lon).toFixed(4)}${lonSuffix}，纬度 ${Math.abs(lat).toFixed(4)}${latSuffix}`
}

export function isStrictCoordinate(value) {
  return coordinateInputPattern.test(String(value ?? '').trim())
}

export function normalizeCoordinateInput(value) {
  if (!isStrictCoordinate(value)) return null
  return Number(value).toFixed(4)
}
