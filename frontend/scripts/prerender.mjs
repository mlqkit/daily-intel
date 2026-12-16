// 构建期预渲染：为每个公开路由生成带独立 <title>/description/OG/Twitter/
// canonical/JSON-LD 的静态 index.html，并把线上 API 的真实数据烘焙进正文，
// 让不执行 JS 的爬虫（社交、百度、SEO 审计工具）也能读到核心数据。
// 页面主体仍会由 SPA 在浏览器端接管并刷新为实时数据（Vue mount 会清空 #app 内的静态内容）。
// 数据来源默认取站点自身 API（VITE_SITE_URL + /api），可用 PRERENDER_API_BASE 覆盖；
// 拉取失败时优雅降级为仅头部元信息，不阻断构建。
// 用法：node scripts/prerender.mjs   （由 npm run build 自动调用）
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { ROUTES, SITE } from '../src/seo/site.js'

const rootDir = join(dirname(fileURLToPath(import.meta.url)), '..')
const distDir = join(rootDir, 'dist')
const templatePath = join(distDir, 'index.html')

function readEnvVar(name) {
  if (process.env[name]) return process.env[name]
  for (const f of ['.env', '.env.local', '.env.production', '.env.production.local']) {
    const p = join(rootDir, f)
    if (!existsSync(p)) continue
    for (const line of readFileSync(p, 'utf8').split(/\r?\n/)) {
      const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.+?)\s*$/)
      if (m && m[1] === name) return m[2].replace(/^["']|["']$/g, '')
    }
  }
  return ''
}

let SITE_URL = (readEnvVar('VITE_SITE_URL') || 'https://mlqk.dev').replace(/\/+$/, '')
const API_BASE = (process.env.PRERENDER_API_BASE || `${SITE_URL}/api`).replace(/\/+$/, '')

if (!existsSync(templatePath)) {
  console.error('[prerender] 找不到 dist/index.html，请先执行 vite build')
  process.exit(1)
}

const template = readFileSync(templatePath, 'utf8')

const esc = (s) =>
  String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')

const money = (v) => (v == null || Number.isNaN(Number(v)) ? '—' : Number(v).toFixed(2))
const pct = (v) => (v == null || Number.isNaN(Number(v)) ? '—' : `${Number(v) > 0 ? '+' : ''}${Number(v).toFixed(2)}%`)
const hhmm = (iso) => (typeof iso === 'string' && iso.length >= 16 ? iso.slice(11, 16) : '')

function fmtNow() {
  try {
    return new Intl.DateTimeFormat('zh-CN', {
      timeZone: 'Asia/Shanghai',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      hour12: false,
    })
      .format(new Date())
      .replace(/\//g, '-')
  } catch {
    return new Date().toISOString().slice(0, 16).replace('T', ' ')
  }
}

async function getJSON(path) {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), 8000)
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      signal: ctrl.signal,
      headers: { Accept: 'application/json' },
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return await res.json()
  } catch (e) {
    console.warn(`[prerender] 拉取 ${path} 失败：${e.message}（将降级为无正文）`)
    return null
  } finally {
    clearTimeout(timer)
  }
}

// ---------- 通用片段 ----------
const STYLE_WRAP =
  "max-width:920px;margin:0 auto;padding:24px 16px 48px;font-family:system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;color:#0F141A;line-height:1.75;"

function pageHeader(route, sources) {
  return `<header style="border-top:3px solid #0F141A;padding-top:16px;margin-bottom:8px;">
        <h1 style="font-size:28px;margin:0 0 8px;">${esc(route.title)}</h1>
        <p style="margin:0 0 4px;color:#3a4450;">${esc(route.description)}</p>
        <p style="margin:0;font-size:13px;color:#6b7683;">数据更新：${esc(fmtNow())}（北京时间） · 数据来源：${esc(sources)}</p>
      </header>`
}

function section(title, inner) {
  return `<section style="margin-top:22px;">
        <h2 style="font-size:18px;border-left:3px solid #b8892b;padding-left:8px;margin:0 0 10px;">${esc(title)}</h2>
        ${inner}
      </section>`
}

function ulList(items) {
  return `<ul style="margin:0;padding-left:20px;">${items.join('')}</ul>`
}

function table(headers, rows) {
  const th = headers.map((h) => `<th style="text-align:left;padding:6px 10px;border-bottom:1px solid #ccc;">${esc(h)}</th>`).join('')
  const tr = rows
    .map(
      (r) =>
        `<tr>${r
          .map((c) => `<td style="padding:6px 10px;border-bottom:1px solid #eee;">${esc(c)}</td>`)
          .join('')}</tr>`
    )
    .join('')
  return `<table style="border-collapse:collapse;width:100%;font-size:14px;"><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table>`
}

// ---------- 各页面正文 ----------
async function buildHome() {
  const [quotes, flashes, deals, fuel] = await Promise.all([
    getJSON('/market/quotes'),
    getJSON('/flash?size=12'),
    getJSON('/deals?size=6'),
    getJSON('/fuel/local'),
  ])
  const q = Array.isArray(quotes) ? quotes : []
  const find = (sym) => q.find((x) => x.symbol === sym)
  const parts = []

  const xau = find('hf_XAU')
  const au0 = find('nf_AU0')
  const oil = find('hf_OIL')
  const cl = find('hf_CL')
  const goldBits = []
  if (xau) goldBits.push(`伦敦金 ${money(xau.price)} ${xau.unit}（${pct(xau.change_pct)}）`)
  if (au0) goldBits.push(`沪金主力 ${money(au0.price)} ${au0.unit}（${pct(au0.change_pct)}）`)
  if (oil) goldBits.push(`布伦特原油 ${money(oil.price)} ${oil.unit}（${pct(oil.change_pct)}）`)
  if (cl) goldBits.push(`纽约原油 ${money(cl.price)} ${cl.unit}（${pct(cl.change_pct)}）`)
  if (goldBits.length) parts.push(section('实时行情', `<p style="margin:0;">${goldBits.map(esc).join('；')}。</p>`))

  const flashItems = flashes?.items || []
  if (flashItems.length) {
    parts.push(
      section(
        '最新情报快讯',
        ulList(
          flashItems.map(
            (it) =>
              `<li style="margin-bottom:6px;"><span style="color:#6b7683;font-variant-numeric:tabular-nums;">${esc(hhmm(it.published_at))}</span> ${esc(it.content)}</li>`
          )
        )
      )
    )
  }

  const dealItems = deals?.items || []
  if (dealItems.length) {
    parts.push(
      section(
        '最新羊毛福利',
        ulList(
          dealItems.map(
            (d) =>
              `<li style="margin-bottom:6px;">${esc(d.title)}${d.price != null ? ` — ¥${esc(money(d.price))}` : ''}${d.mall ? `（${esc(d.mall)}）` : ''}</li>`
          )
        )
      )
    )
  }

  if (fuel?.national_avg) {
    const a = fuel.national_avg
    parts.push(
      section(
        '全国油价均价',
        `<p style="margin:0;">92# 汽油 ${money(a.p92)} 元/升；95# 汽油 ${money(a.p95)} 元/升；98# 汽油 ${money(a.p98)} 元/升；0# 柴油 ${money(a.p0)} 元/升。${fuel?.prices?.adjust_note ? esc(fuel.prices.adjust_note) : ''}</p>`
      )
    )
  }

  return { html: parts.join(''), sources: '新浪财经（快讯/行情）、今日油价网、值得海淘' }
}

async function buildFlash() {
  const data = await getJSON('/flash?size=20')
  const items = data?.items || []
  if (!items.length) return { html: '', sources: '新浪财经 7×24' }
  const rows = items.map((it) => [hhmm(it.published_at), it.content])
  return {
    html: section('最新快讯（按时间倒序）', table(['时间', '快讯'], rows)),
    sources: '新浪财经 7×24',
  }
}

async function buildDeals() {
  const data = await getJSON('/deals?size=24')
  const items = data?.items || []
  if (!items.length) return { html: '', sources: '值得海淘 / 淘宝联盟 / 多多进宝' }
  const rows = items.map((d) => [d.title, d.price != null ? `¥${money(d.price)}` : '—', d.mall || '', d.category || ''])
  return {
    html: section('最新优惠（网购好价 / 白嫖资源）', table(['商品', '价格', '商城', '分类'], rows)),
    sources: '值得海淘 / 淘宝联盟 / 多多进宝',
  }
}

async function buildGold() {
  const [quotes, cn, kline] = await Promise.all([
    getJSON('/market/quotes'),
    getJSON('/market/gold-cn'),
    getJSON('/market/kline/XAU?limit=30'),
  ])
  const parts = []
  const q = Array.isArray(quotes) ? quotes : []
  if (q.length) {
    parts.push(
      section(
        '实时行情',
        table(
          ['品种', '最新价', '涨跌幅', '单位'],
          q.map((x) => [x.name, money(x.price), pct(x.change_pct), x.unit || ''])
        )
      )
    )
  }
  if (cn?.jewelry?.length) {
    const avg = cn.jewelry_avg != null ? `<p style="margin:0 0 8px;">品牌首饰金均价 ${money(cn.jewelry_avg)} 元/克。</p>` : ''
    parts.push(
      section(
        '品牌首饰金',
        avg + table(['品牌', '价格(元/克)', '涨跌幅'], cn.jewelry.slice(0, 11).map((j) => [j.name, money(j.price), pct(j.change_pct)]))
      )
    )
  }
  if (cn?.banks?.length) {
    parts.push(
      section(
        '银行账户金（买卖价）',
        table(
          ['银行 / 产品', '买入', '卖出', '涨跌幅'],
          cn.banks.map((b) => [b.product || b.name, money(b.buy), money(b.sell), pct(b.change_pct)])
        )
      )
    )
  }
  const pts = kline?.points || []
  if (pts.length) {
    const last = pts.slice(-10)
    parts.push(
      section(
        '近 10 日伦敦金收盘走势',
        table(['日期', '收盘(美元/盎司)'], last.map((p) => [p.date, money(p.close)]))
      )
    )
  }
  return { html: parts.join(''), sources: '新浪财经、金投网' }
}

async function buildFuel() {
  const [all, local] = await Promise.all([getJSON('/fuel/all'), getJSON('/fuel/local')])
  const parts = []
  if (local?.national_avg) {
    const a = local.national_avg
    parts.push(
      section(
        '全国油价均价',
        `<p style="margin:0;">92# 汽油 ${money(a.p92)} 元/升；95# 汽油 ${money(a.p95)} 元/升；98# 汽油 ${money(a.p98)} 元/升；0# 柴油 ${money(a.p0)} 元/升。${local?.prices?.adjust_note ? esc(local.prices.adjust_note) : ''}</p>`
      )
    )
  }
  const rows = Array.isArray(all) ? all : all?.items || []
  if (rows.length) {
    parts.push(
      section(
        '全国各省油价（元/升）',
        table(
          ['省份', '92#', '95#', '98#', '0#柴油'],
          rows.map((r) => [r.province, money(r.p92), money(r.p95), money(r.p98), money(r.p0)])
        )
      )
    )
  }
  return { html: parts.join(''), sources: '今日油价网' }
}

const BUILDERS = {
  home: buildHome,
  flash: buildFlash,
  deals: buildDeals,
  gold: buildGold,
  fuel: buildFuel,
}

// ---------- head / noscript ----------
function jsonLd(route, canonical) {
  const graph = [
    {
      '@type': 'WebSite',
      '@id': `${SITE_URL}/#website`,
      name: SITE.name,
      url: `${SITE_URL}/`,
      inLanguage: SITE.lang,
      description: SITE.defaultDescription,
    },
    {
      '@type': 'WebPage',
      '@id': `${canonical}#webpage`,
      url: canonical,
      name: route.title,
      description: route.description,
      isPartOf: { '@id': `${SITE_URL}/#website` },
      inLanguage: SITE.lang,
    },
    {
      '@type': 'BreadcrumbList',
      itemListElement: [
        { '@type': 'ListItem', position: 1, name: '首页', item: `${SITE_URL}/` },
        ...(route.path === '/'
          ? []
          : [{ '@type': 'ListItem', position: 2, name: route.title, item: canonical }]),
      ],
    },
  ]
  return JSON.stringify({ '@context': 'https://schema.org', '@graph': graph })
}

function headBlock(route, canonical, image) {
  return [
    `<meta name="keywords" content="${esc(route.keywords)}" />`,
    `<link rel="canonical" href="${esc(canonical)}" />`,
    `<meta property="og:site_name" content="${esc(SITE.name)}" />`,
    `<meta property="og:locale" content="${SITE.locale}" />`,
    `<meta property="og:type" content="website" />`,
    `<meta property="og:title" content="${esc(route.title)}" />`,
    `<meta property="og:description" content="${esc(route.description)}" />`,
    `<meta property="og:url" content="${esc(canonical)}" />`,
    `<meta property="og:image" content="${esc(image)}" />`,
    `<meta name="twitter:card" content="summary_large_image" />`,
    `<meta name="twitter:title" content="${esc(route.title)}" />`,
    `<meta name="twitter:description" content="${esc(route.description)}" />`,
    `<meta name="twitter:image" content="${esc(image)}" />`,
    `<script type="application/ld+json" id="seo-jsonld">${jsonLd(route, canonical)}</script>`,
  ].join('\n    ')
}

function fallbackBlock(route) {
  const nav = ROUTES.map(
    (r) => `          <li><a href="${r.path}">${esc(r.name === 'home' ? '首页' : r.title)}</a></li>`
  ).join('\n')
  return `<!--seo:start-->
      <div class="seo-fallback" style="max-width: 720px; margin: 48px auto; padding: 0 16px; font-family: system-ui, -apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif; color: #0F141A; line-height: 1.7;">
        <h1>${esc(route.title)}</h1>
        <p>${esc(route.description)}</p>
        <ul>
${nav}
        </ul>
        <p>你的浏览器未启用 JavaScript，页面内容无法完整展示。</p>
      </div>
      <!--seo:end-->`
}

function render(route, contentHtml) {
  const canonical = `${SITE_URL}${route.path}`
  const image = `${SITE_URL}${SITE.image}`
  let html = template

  html = html.replace(/<title>[\s\S]*?<\/title>/, `<title>${esc(route.title)}</title>`)
  html = html.replace(
    /(<meta\s+name="description"\s+content=")[^"]*(")/,
    `$1${esc(route.description)}$2`
  )
  html = html.replace('</head>', `    ${headBlock(route, canonical, image)}\n  </head>`)

  const body =
    contentHtml && contentHtml.trim()
      ? `<div class="seo-content" style="${STYLE_WRAP}">${contentHtml}</div>`
      : ''
  html = html.replace('<div id="app"></div>', `<div id="app">${body}</div>`)

  html = html.replace(/<!--seo:start-->[\s\S]*?<!--seo:end-->/, fallbackBlock(route))
  return html
}

// ---------- 主流程 ----------
console.log(`[prerender] 站点域名：${SITE_URL}；数据来源：${API_BASE}`)
for (const route of ROUTES) {
  let contentHtml = ''
  try {
    const builder = BUILDERS[route.name]
    if (builder) {
      const result = await builder()
      if (result?.html) {
        contentHtml = pageHeader(route, result.sources) + result.html
      }
    }
  } catch (e) {
    console.warn(`[prerender] ${route.path} 正文生成失败：${e.message}`)
  }

  const html = render(route, contentHtml)
  const outDir = route.path === '/' ? distDir : join(distDir, route.path.replace(/^\//, ''))
  mkdirSync(outDir, { recursive: true })
  writeFileSync(join(outDir, 'index.html'), html)
  console.log(`[prerender] ${route.path} -> ${join(outDir, 'index.html')}${contentHtml ? '' : '（无正文）'}`)
}

const robots = ['User-agent: *', 'Allow: /', 'Disallow: /admin', 'Disallow: /api', '', `Sitemap: ${SITE_URL}/sitemap.xml`, ''].join('\n')
writeFileSync(join(distDir, 'robots.txt'), robots)

const today = new Date().toISOString().slice(0, 10)
const urls = ROUTES.map((r) => {
  const loc = `${SITE_URL}${r.path}`
  return ['  <url>', `    <loc>${esc(loc)}</loc>`, `    <lastmod>${today}</lastmod>`, `    <changefreq>${r.changefreq}</changefreq>`, `    <priority>${r.priority}</priority>`, '  </url>'].join('\n')
}).join('\n')
writeFileSync(
  join(distDir, 'sitemap.xml'),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`
)
console.log('[prerender] robots.txt / sitemap.xml 已生成')
