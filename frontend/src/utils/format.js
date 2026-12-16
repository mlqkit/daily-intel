export function money(v, digits = 2) {
  if (v === null || v === undefined || Number.isNaN(v)) return '—'
  return Number(v).toLocaleString('zh-CN', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
}

export function dateTime(input) {
  if (!input) return ''
  const t = new Date(String(input).replace(' ', 'T'))
  if (Number.isNaN(t.getTime())) return ''
  const p = (n) => String(n).padStart(2, '0')
  return `${t.getFullYear()}-${p(t.getMonth() + 1)}-${p(t.getDate())} ${p(t.getHours())}:${p(t.getMinutes())}`
}

export function timeAgo(input) {
  if (!input) return ''
  const t = new Date(String(input).replace(' ', 'T'))
  if (Number.isNaN(t.getTime())) return ''
  const diff = Date.now() - t.getTime()
  if (diff < 60_000) return '刚刚'
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} 分钟前`
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} 小时前`
  if (diff < 7 * 86_400_000) return `${Math.floor(diff / 86_400_000)} 天前`
  return `${t.getMonth() + 1}月${t.getDate()}日`
}

export function clockTime(input) {
  if (!input) return ''
  const t = new Date(String(input).replace(' ', 'T'))
  if (Number.isNaN(t.getTime())) return ''
  return `${String(t.getHours()).padStart(2, '0')}:${String(t.getMinutes()).padStart(2, '0')}`
}

export function dayLabel(input) {
  if (!input) return ''
  const t = new Date(String(input).replace(' ', 'T'))
  if (Number.isNaN(t.getTime())) return ''
  const now = new Date()
  const sameDay =
    t.getFullYear() === now.getFullYear() &&
    t.getMonth() === now.getMonth() &&
    t.getDate() === now.getDate()
  return sameDay ? '今天' : `${t.getMonth() + 1}月${t.getDate()}日`
}

export function hostOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return ''
  }
}
