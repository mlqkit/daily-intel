// 客户端 SEO head 管理：路由切换时更新 title / description / keywords /
// Open Graph / Twitter Card / canonical / robots / JSON-LD。
// 首次直达由构建期预渲染写入静态标签，这里负责 SPA 内部跳转时保持一致。
import { SITE, routeByName } from './site'

function siteOrigin() {
  const fromEnv = import.meta.env?.VITE_SITE_URL
  const origin = fromEnv || (typeof window !== 'undefined' ? window.location.origin : '')
  return String(origin).replace(/\/+$/, '')
}

function upsertMeta(attr, key, content) {
  if (content == null) return
  let el = document.head.querySelector(`meta[${attr}="${key}"]`)
  if (!el) {
    el = document.createElement('meta')
    el.setAttribute(attr, key)
    document.head.appendChild(el)
  }
  el.setAttribute('content', content)
}

function removeMeta(attr, key) {
  document.head.querySelectorAll(`meta[${attr}="${key}"]`).forEach((el) => el.remove())
}

function upsertLink(rel, href) {
  let el = document.head.querySelector(`link[rel="${rel}"]`)
  if (!href) {
    if (el) el.remove()
    return
  }
  if (!el) {
    el = document.createElement('link')
    el.setAttribute('rel', rel)
    document.head.appendChild(el)
  }
  el.setAttribute('href', href)
}

function upsertJsonLd(id, data) {
  let el = document.getElementById(id)
  if (!data) {
    if (el) el.remove()
    return
  }
  if (!el) {
    el = document.createElement('script')
    el.type = 'application/ld+json'
    el.id = id
    document.head.appendChild(el)
  }
  el.textContent = JSON.stringify(data)
}

function buildJsonLd(origin, route, canonical, isAdmin) {
  const base = origin || ''
  const graph = [
    {
      '@type': 'WebSite',
      '@id': `${base}/#website`,
      name: SITE.name,
      url: `${base}/`,
      inLanguage: SITE.lang,
      description: SITE.defaultDescription,
    },
  ]
  if (!isAdmin && route) {
    graph.push({
      '@type': 'WebPage',
      '@id': `${canonical}#webpage`,
      url: canonical,
      name: route.title,
      description: route.description,
      isPartOf: { '@id': `${base}/#website` },
      inLanguage: SITE.lang,
    })
    graph.push({
      '@type': 'BreadcrumbList',
      itemListElement: [
        { '@type': 'ListItem', position: 1, name: '首页', item: `${base}/` },
        ...(route.path === '/'
          ? []
          : [{ '@type': 'ListItem', position: 2, name: route.title, item: canonical }]),
      ],
    })
  }
  return { '@context': 'https://schema.org', '@graph': graph }
}

export function applySeo(to) {
  const origin = siteOrigin()
  const isAdmin = Boolean(to?.meta?.admin)
  const route = isAdmin ? null : routeByName(to?.name)

  const title = isAdmin
    ? `${to?.meta?.title || '管理端'} · ${SITE.name}`
    : route?.title || SITE.defaultTitle
  const description = route?.description || SITE.defaultDescription
  const canonical = route ? `${origin}${route.path}` : ''
  const image = `${origin}${SITE.image}`

  document.title = title

  upsertMeta('name', 'description', description)
  if (route?.keywords) upsertMeta('name', 'keywords', route.keywords)
  else removeMeta('name', 'keywords')

  // 管理端整站不收录
  upsertMeta('name', 'robots', isAdmin ? 'noindex,nofollow' : 'index,follow,max-image-preview:large')

  upsertLink('canonical', canonical || null)

  upsertMeta('property', 'og:site_name', SITE.name)
  upsertMeta('property', 'og:locale', SITE.locale)
  upsertMeta('property', 'og:type', 'website')
  upsertMeta('property', 'og:title', title)
  upsertMeta('property', 'og:description', description)
  upsertMeta('property', 'og:url', canonical || null)
  upsertMeta('property', 'og:image', route ? image : null)

  upsertMeta('name', 'twitter:card', 'summary_large_image')
  upsertMeta('name', 'twitter:title', title)
  upsertMeta('name', 'twitter:description', description)
  upsertMeta('name', 'twitter:image', route ? image : null)

  upsertJsonLd('seo-jsonld', buildJsonLd(origin, route, canonical, isAdmin))
}
