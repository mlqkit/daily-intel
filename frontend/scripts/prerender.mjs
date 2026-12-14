// 构建期预渲染：为每个公开路由生成带独立 <title>/description/OG/Twitter/
// canonical/JSON-LD 的静态 index.html，并输出 robots.txt 与 sitemap.xml。
// 目的：让不执行 JS 的社交爬虫与百度等搜索引擎拿到正确的每页元信息与基础内容。
// 说明：页面主体仍是 CSR（列表数据在运行时经 /api 拉取）；本脚本只烘焙「头部元信息 + noscript 兜底内容」。
// 用法：node scripts/prerender.mjs   （由 npm run build 自动调用）
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { ROUTES, SITE } from '../src/seo/site.js'

const rootDir = join(dirname(fileURLToPath(import.meta.url)), '..')
const distDir = join(rootDir, 'dist')
const templatePath = join(distDir, 'index.html')

// 读取 VITE_SITE_URL：优先环境变量，其次 frontend/.env(.production)，最后占位默认
function readSiteUrl() {
  if (process.env.VITE_SITE_URL) return process.env.VITE_SITE_URL
  for (const f of ['.env', '.env.local', '.env.production', '.env.production.local']) {
    const p = join(rootDir, f)
    if (!existsSync(p)) continue
    for (const line of readFileSync(p, 'utf8').split(/\r?\n/)) {
      const m = line.match(/^\s*VITE_SITE_URL\s*=\s*(.+?)\s*$/)
      if (m) return m[1].replace(/^["']|["']$/g, '')
    }
  }
  return ''
}

let SITE_URL = readSiteUrl().replace(/\/+$/, '')
if (!SITE_URL) {
  SITE_URL = 'https://intel.example.com'
  console.warn(
    `\n[prerender] 未设置 VITE_SITE_URL，回退占位域名 ${SITE_URL}。` +
      `\n[prerender] 请设置 VITE_SITE_URL=https://你的域名 后重新构建，否则 canonical/sitemap 会指向错误域名。\n`
  )
}

if (!existsSync(templatePath)) {
  console.error('[prerender] 找不到 dist/index.html，请先执行 vite build')
  process.exit(1)
}

const template = readFileSync(templatePath, 'utf8')

const esc = (s) =>
  String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')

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

function render(route) {
  const canonical = `${SITE_URL}${route.path}`
  const image = `${SITE_URL}${SITE.image}`
  let html = template

  // title
  html = html.replace(/<title>[\s\S]*?<\/title>/, `<title>${esc(route.title)}</title>`)
  // description（替换默认的那条）
  html = html.replace(
    /(<meta\s+name="description"\s+content=")[^"]*(")/,
    `$1${esc(route.description)}$2`
  )
  // 注入 per-route head 标签
  html = html.replace('</head>', `    ${headBlock(route, canonical, image)}\n  </head>`)
  // 替换 noscript 兜底内容
  html = html.replace(/<!--seo:start-->[\s\S]*?<!--seo:end-->/, fallbackBlock(route))

  return html
}

// 生成每个路由的静态文件
for (const route of ROUTES) {
  const html = render(route)
  const outDir = route.path === '/' ? distDir : join(distDir, route.path.replace(/^\//, ''))
  mkdirSync(outDir, { recursive: true })
  writeFileSync(join(outDir, 'index.html'), html)
  console.log(`[prerender] ${route.path} -> ${join(outDir, 'index.html')}`)
}

// robots.txt
const robots = [
  'User-agent: *',
  'Allow: /',
  'Disallow: /admin',
  'Disallow: /api',
  '',
  `Sitemap: ${SITE_URL}/sitemap.xml`,
  '',
].join('\n')
writeFileSync(join(distDir, 'robots.txt'), robots)
console.log('[prerender] robots.txt')

// sitemap.xml
const today = new Date().toISOString().slice(0, 10)
const urls = ROUTES.map((r) => {
  const loc = `${SITE_URL}${r.path}`
  return [
    '  <url>',
    `    <loc>${esc(loc)}</loc>`,
    `    <lastmod>${today}</lastmod>`,
    `    <changefreq>${r.changefreq}</changefreq>`,
    `    <priority>${r.priority}</priority>`,
    '  </url>',
  ].join('\n')
}).join('\n')
const sitemap = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`
writeFileSync(join(distDir, 'sitemap.xml'), sitemap)
console.log('[prerender] sitemap.xml')
console.log(`[prerender] 完成，站点域名：${SITE_URL}`)
