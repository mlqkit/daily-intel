// 站点与各路由的 SEO 元数据（纯数据模块，客户端 head 管理与构建期预渲染脚本共用）。
// 注意：本文件不得引入 Vue 或浏览器 API，构建期会被 Node 直接 import。

export const SITE = {
  name: '情报台',
  tagline: '每日快讯 · 行情 · 福利',
  locale: 'zh_CN',
  lang: 'zh-CN',
  // 社交分享默认封面（站内已有资源）
  image: '/brand/mark-badge-256.png',
  defaultTitle: '情报台 · 每日快讯与行情',
  defaultDescription: '情报快讯、羊毛福利、今日黄金、各地油价，一屏看完。',
}

// 可被搜索引擎收录的公开路由（不含 /admin）
export const ROUTES = [
  {
    name: 'home',
    path: '/',
    title: '情报台 · 每日快讯与行情',
    description:
      '情报快讯、羊毛福利、今日黄金、各地油价，一屏看完。7×24 财经快讯、实时金银原油行情、全国油价与网购优惠聚合。',
    keywords: '情报台,每日快讯,财经快讯,羊毛福利,今日黄金,金价,油价,网购优惠',
    changefreq: 'hourly',
    priority: '1.0',
  },
  {
    name: 'flash',
    path: '/flash',
    title: '情报快讯 · 7×24 财经快讯',
    description:
      '7×24 财经快讯，实时播报宏观经济、股市、商品与政策要闻，按时间倒序，支持关键词搜索。',
    keywords: '财经快讯,7×24快讯,实时新闻,宏观经济,股市快讯,情报台',
    changefreq: 'hourly',
    priority: '0.9',
  },
  {
    name: 'deals',
    path: '/deals',
    title: '羊毛福利 · 全网折扣优惠',
    description:
      '全网折扣优惠与白嫖资源聚合：淘宝联盟、多多进宝、值得海淘好价，支持按分类、商城、标签筛选。',
    keywords: '羊毛福利,折扣优惠,网购优惠,淘宝联盟,多多进宝,好价,白嫖资源',
    changefreq: 'hourly',
    priority: '0.9',
  },
  {
    name: 'gold',
    path: '/gold',
    title: '今日黄金 · 国际与国内金价',
    description:
      '今日黄金实时行情：伦敦金、沪金主力、品牌首饰金与四大行账户金买卖价，附日线与 5 分钟分时走势。',
    keywords: '今日黄金,金价,伦敦金,沪金,首饰金,账户金,黄金走势',
    changefreq: 'hourly',
    priority: '0.8',
  },
  {
    name: 'fuel',
    path: '/fuel',
    title: '各地油价 · 全国 31 省汽油柴油价格',
    description:
      '全国各地油价查询：按 IP 自动定位省份，展示 92#、95#、98# 汽油与 0# 柴油价格及全国均价。',
    keywords: '油价,今日油价,92号汽油,95号汽油,柴油价格,各省油价,全国油价',
    changefreq: 'daily',
    priority: '0.8',
  },
]

export function routeByName(name) {
  return ROUTES.find((r) => r.name === name) || null
}
