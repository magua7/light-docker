import http from './http'

function normalizeFileApiPath(fileUrl) {
  if (!fileUrl) return ''

  const raw = String(fileUrl)
  try {
    const parsed = new URL(raw, window.location.origin)
    if (parsed.pathname.startsWith('/api/files/')) {
      return parsed.pathname.replace(/^\/api/, '')
    }
    if (parsed.pathname.startsWith('/files/')) {
      return parsed.pathname
    }
  } catch {
    // Fall through to string normalization below.
  }

  if (raw.startsWith('/api/files/')) return raw.replace(/^\/api/, '')
  return raw
}

export const fetchProtectedFile = (fileUrl) =>
  http.get(normalizeFileApiPath(fileUrl), {
    responseType: 'blob',
    silentError: true
  })
