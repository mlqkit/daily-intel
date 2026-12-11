// 访问上报：visitor 长期存 localStorage，session 每 30 分钟轮换一次
const VISITOR_KEY = 'di_vid'
const SESSION_KEY = 'di_sid'
const SESSION_TTL = 30 * 60 * 1000

function uid(prefix) {
  const rand =
    globalThis.crypto?.randomUUID?.() ||
    `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`
  return `${prefix}_${rand.replace(/-/g, '').slice(0, 24)}`
}

function safeGet(key) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

function safeSet(key, value) {
  try {
    localStorage.setItem(key, value)
  } catch {
    /* 隐私模式下忽略 */
  }
}

export function getVisitorId() {
  let id = safeGet(VISITOR_KEY)
  if (!id) {
    id = uid('v')
    safeSet(VISITOR_KEY, id)
  }
  return id
}

export function getSessionId() {
  const raw = safeGet(SESSION_KEY)
  if (raw) {
    const [id, ts] = raw.split('|')
    if (id && ts && Date.now() - Number(ts) < SESSION_TTL) {
      safeSet(SESSION_KEY, `${id}|${Date.now()}`)
      return id
    }
  }
  const id = uid('s')
  safeSet(SESSION_KEY, `${id}|${Date.now()}`)
  return id
}

export function reportPageView(path) {
  if (!path || path.startsWith('/admin')) return
  try {
    // 用 fetch 而非 sendBeacon：beacon 不能带自定义头，visitor 会丢失
    fetch('/api/track', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Visitor-Id': getVisitorId(),
        'X-Session-Id': getSessionId(),
      },
      body: JSON.stringify({ path }),
      keepalive: true,
    }).catch(() => {})
  } catch {
    /* 上报失败不影响页面 */
  }
}

export function reportDealClick(dealId) {
  if (!dealId) return
  try {
    fetch(`/api/deals/${dealId}/click`, {
      method: 'POST',
      headers: { 'X-Visitor-Id': getVisitorId() },
      keepalive: true,
    }).catch(() => {})
  } catch {
    /* 上报失败不影响跳转 */
  }
}
