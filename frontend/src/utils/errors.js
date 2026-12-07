const STATUS_MESSAGES = {
  400: '请求有误，请稍后重试',
  401: '访问受限，请稍后重试',
  403: '访问受限，请稍后重试',
  404: '内容暂时无法获取，请稍后重试',
  408: '请求超时，请稍后重试',
  409: '请求冲突，请稍后重试',
  422: '请求有误，请稍后重试',
  429: '访问太频繁，请稍后再试',
}

/**
 * 把 axios 错误转成面向用户的提示，绝不透出状态码、英文异常等技术信息。
 */
export function friendlyHttpMessage(err, fallback = '数据加载失败，请稍后重试') {
  const status = err?.response?.status

  if (!err?.response) {
    if (err?.code === 'ECONNABORTED' || err?.code === 'ETIMEDOUT') {
      return '请求超时，请稍后重试'
    }
    return '网络连接失败，请检查网络后重试'
  }

  if (status >= 500) return '服务暂时不可用，请稍后重试'
  return STATUS_MESSAGES[status] || fallback
}

/**
 * 包装成带友好文案的 Error，同时保留 status/cause 供控制台排查。
 */
export function wrapHttpError(err, fallback) {
  const wrapped = new Error(friendlyHttpMessage(err, fallback))
  wrapped.status = err?.response?.status
  wrapped.code = err?.code
  wrapped.cause = err
  return wrapped
}

const TECHNICAL_TEXT = /request failed|status code|network error|timeout of|econn|err_/i

/**
 * 展示层兜底：即使上游漏传原始异常，界面也不出现英文技术信息。
 */
export function readableErrorText(error) {
  const text = String(error || '').trim()
  if (!text || TECHNICAL_TEXT.test(text)) return '服务暂时不可用，请稍后重试'
  return text
}
