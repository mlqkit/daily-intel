# 情报台 · Daily Intel

> 情报快讯、羊毛福利、今日黄金、各地油价四合一的门户站，带管理端。前后端分离，用户端响应式适配桌面与手机，管理端为桌面工作台（不做响应式）。

![Vue 3](https://img.shields.io/badge/Vue-3-42b883?logo=vuedotjs&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.116-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue)

<!-- 截图占位：把首页/管理端截图放到 docs/screenshot.png 后取消下面一行注释 -->
<!-- ![首页](docs/screenshot.png) -->

## 特性

- **四合一门户**：情报快讯、羊毛福利、今日黄金、各地油价，一屏看完
- **按 IP 定位**：油价页自动识别访客省份，展示本地油价与全国均价
- **管理端** `/admin`：流量总览（PV/UV、趋势、页面排行、来源、设备、地区、实时在线）、RSS 源管理、系统状态与手动触发采集
- **智能去重**：羊毛信息跨源按「归一化标题 + 价格」指纹去重，30 天内同一商品只留一条
- **全时区**：代码不硬编码时区，统一按 `TZ_NAME` 计算入库、日志、定时任务与统计分桶
- **前后端分离**：Vue 3 SPA + FastAPI，生产用 Docker 两容器部署

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Vue 3 + Vue Router + Element Plus（按需引入）+ ECharts + Vite |
| 后端 | Python 3.12 + FastAPI + SQLAlchemy + APScheduler |
| 数据库 | TiDB Cloud Serverless / MySQL（协议兼容，改 `.env` 即可切换） |
| 部署 | Docker + Docker Compose + Nginx + GitHub Actions |

## 目录结构

```
daily-intel/
├─ backend/
│  ├─ app/
│  │  ├─ main.py              FastAPI 入口、定时任务、CORS
│  │  ├─ config.py            环境变量配置
│  │  ├─ db.py                建库、连接池、建表
│  │  ├─ models.py            5 张表
│  │  ├─ schemas.py           接口出参
│  │  ├─ routers/             flash / deals / market / fuel / rss / admin / stats
│  │  └─ services/
│  │     ├─ collector.py      采集调度（幂等落库）
│  │     ├─ geo.py            IP 归属地解析（ip2region 离线库）
│  │     ├─ dedupe.py         羊毛去重指纹
│  │     └─ collectors/       各类数据源采集器
│  ├─ Dockerfile
│  ├─ requirements.txt
│  └─ .env.example
├─ frontend/
│  ├─ src/
│  │  ├─ views/               首页 + 四个栏目页 + 管理端
│  │  ├─ components/          报头、行情条、走势图、状态块
│  │  └─ styles/              设计令牌与全局样式
│  ├─ Dockerfile
│  ├─ nginx.conf              容器内 nginx：静态托管 + 反代 /api
│  ├─ package.json
│  └─ vite.config.js
├─ deploy/
│  └─ nginx-site.conf         宿主机 Nginx 站点示例（TLS + 反代）
├─ .github/workflows/deploy.yml   CI/CD：构建镜像 → 推送 GHCR → SSH 部署
├─ docker-compose.yml
├─ LICENSE
└─ README.md
```

## 快速开始（本地开发）

需要 Python 3.12+ 与 Node 18+。

```bash
# 后端（首次会自动建虚拟环境、装依赖、建库建表、采集一次数据）
start-backend.bat

# 前端
start-frontend.bat
```

打开 http://localhost:5173 ，后端接口文档在 http://127.0.0.1:8000/docs 。

> 也可以手动启动：
> ```bash
> cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
> .venv/Scripts/python -m uvicorn app.main:app --reload
> cd frontend && npm install && npm run dev
> ```

## 配置

复制 `backend/.env.example` 为 `backend/.env`：

```env
# 数据库：TiDB / MySQL
DB_HOST=127.0.0.1
DB_PORT=4000          # TiDB 默认 4000，MySQL 默认 3306
DB_USER=root
DB_PASSWORD=你的密码
DB_NAME=daily_intel
DB_CHARSET=utf8mb4
DB_SSL=false          # TiDB Cloud Serverless 强制 TLS，用它时设为 true

# 时区：部署在国外服务器也统一按中国时间
TZ_NAME=Asia/Shanghai

# 无法识别 IP 时展示的默认省份
DEFAULT_PROVINCE=北京

# 管理端令牌，上线前务必修改
ADMIN_TOKEN=change-me-in-production
```

库和表会在启动时自动创建，无需手动执行 SQL。旧库升级时字段会自动补齐。

> **TiDB Cloud Serverless 提示**：连接必须走 TLS，设 `DB_SSL=true`；其用户名带集群前缀，格式为 `<集群前缀>.<用户名>`（前缀在控制台连接信息里可见）。

### 时区说明

代码里**没有硬编码任何时区**，全部读 `TZ_NAME`：

- 入库时间：`utils/timeutil.now()` 按该时区取当前时间
- 日志时间：自定义 Formatter，日志与数据时间一致
- 定时任务：APScheduler 按该时区触发
- 统计分桶：按该时区的自然日/小时聚合
- RSS 的 UTC 发布时间：转换成该时区后入库

部署到国外服务器时，服务器系统时区不用改，保持 `TZ_NAME=Asia/Shanghai` 即可。

### 管理端

打开 `/admin`，输入 `ADMIN_TOKEN` 即可进入（令牌只存在浏览器 localStorage）。接口层用 `X-Admin-Token` 请求头校验，未授权返回 401。生产环境建议再用 Nginx 给 `/admin` 加一层 IP 白名单或 basic auth。

### 访问统计

前端在每次路由切换时 `POST /api/track` 上报路径，后端记录 IP、省份、设备、浏览器、来源域名。统计会跳过爬虫 UA、`/admin` 页面与静态资源。内网 IP 不记省份。

### 羊毛去重

`services/dedupe.py` 把标题转小写、去掉标点与促销词（如「限时秒杀」「京东自营」「plus会员」），再和价格一起做 SHA1 指纹。采集时按「external_id → 指纹 → 近似标题」三级判断，30 天窗口内重复的跳过。历史数据启动时会自动回填指纹。

## 部署（Docker + GitHub Actions）

架构：**后端容器**（uvicorn，单实例跑 APScheduler）+ **前端容器**（nginx 托管静态并反代 `/api`），宿主机 Nginx 做 TLS 并反代到前端容器的 `127.0.0.1:8080`。数据库用 TiDB Cloud Serverless（外部）。

```
浏览器 → 宿主机 Nginx(443/TLS) → frontend 容器(:80) → backend 容器(:8000) → TiDB Cloud
```

> **后端必须单实例**：APScheduler 是进程内定时任务，多副本会重复采集，别用 `docker compose --scale`。

涉及文件：`backend/Dockerfile`、`frontend/Dockerfile` + `frontend/nginx.conf`、`docker-compose.yml`、`deploy/nginx-site.conf`、`.github/workflows/deploy.yml`。

### 1. 服务器一次性准备

```bash
# 项目放在 /opt/docker/daily-intel（可自定义，对应 DEPLOY_PATH）
sudo mkdir -p /opt/docker/daily-intel && sudo chown -R $USER:$USER /opt/docker
cd /opt/docker/daily-intel

# 放 docker-compose.yml，并准备两份配置：
cp backend/.env.example backend/.env   # 填 TiDB 连接（含 DB_SSL=true）、ADMIN_TOKEN
cp .env.example .env                   # 填 GHCR_OWNER（=你的 GitHub 用户名/组织）
```

宿主机 Nginx：把 `deploy/nginx-site.conf` 拷到 `/etc/nginx/conf.d/`，改域名，签证书（`sudo certbot --nginx -d 你的域名`），`nginx -t && nginx -s reload`。

### 2. GitHub 仓库 Secrets

推送代码到 GitHub 后，在仓库 `Settings → Secrets and variables → Actions` 配置：

| Secret | 说明 |
|---|---|
| `DEPLOY_HOST` | 服务器 IP / 域名 |
| `DEPLOY_USER` | SSH 用户名（需在 docker 组，或脚本内用 sudo） |
| `DEPLOY_SSH_KEY` | 部署用私钥（对应公钥已加入服务器 `~/.ssh/authorized_keys`） |
| `DEPLOY_PORT` | SSH 端口，可留空默认 22 |
| `DEPLOY_PATH` | 服务器项目目录，如 `/opt/docker/daily-intel` |

镜像推送到 GHCR 默认走仓库自带的 `GITHUB_TOKEN`，无需额外配置。若 GHCR 包设为**公开**，可删掉 workflow 里 `docker login` 那一行，服务器拉取无需登录。

### 3. 流水线

`push` 到 `main`（或手动 `workflow_dispatch`）即触发：

1. 并行构建 `backend`、`frontend` 两个镜像，打 `latest` 与 `sha-<短哈希>` 两个标签，推到 `ghcr.io/<owner>/daily-intel-{backend,frontend}`；
2. SSH 到服务器 `docker compose pull && docker compose up -d --wait`；等健康检查通过后还会用 `curl` 验证 `http://127.0.0.1:8080/` 和 `/api`，两者都 200 才算部署成功。

> 启动采集在后台线程执行，uvicorn 会先对外提供服务，不会因为首次采集阻塞导致部署后几分钟内 502。

> **arm64 服务器**（如 Oracle Cloud Ampere、Apple Silicon）需要在 workflow 中通过 QEMU 交叉构建：`docker/setup-qemu-action` + `build-push-action` 的 `platforms: linux/arm64`（仓库已内置）。

### 4. 回滚

把服务器根目录 `.env` 的 `IMAGE_TAG` 改成某个 `sha-xxxxxxx`，再 `docker compose pull && docker compose up -d` 即可。

### 5. 本地验证镜像（可选）

```bash
docker compose build
docker compose up -d
curl http://127.0.0.1:8080/api
```

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/flash?page=&size=&keyword=` | 快讯分页，按时间倒序 |
| GET | `/api/deals?page=&size=&keyword=&category=&mall=` | 羊毛分页，支持筛选 |
| GET | `/api/deals/facets` | 分类、商城聚合，供筛选用 |
| GET | `/api/market/quotes` | 实时行情（黄金、原油） |
| GET | `/api/market/gold-cn` | 国内金价：品牌首饰金 + 四大行账户金（买入/卖出/点差/费率说明） |
| GET | `/api/market/gold-cn/kline?days=&code=` | 指定银行金价日线，code 为工行/中行/农行/建行的报价代码 |
| GET | `/api/market/gold-cn/intraday?code=&bars=` | 指定银行 5 分钟分时，用于看盘中波动 |
| GET | `/api/market/kline/{symbol}?limit=` | 日线，symbol 为 XAU / OIL / CL |
| GET | `/api/fuel/local` | **按请求 IP 自动定位省份**，返回该省油价与全国均价 |
| GET | `/api/fuel/all` | 全国 31 省油价 |
| GET | `/api/rss/articles` | RSS 文章分页 |
| POST | `/api/track` | 前端访问上报 |

管理端接口（需 `X-Admin-Token`）：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/admin/health` | 数据量、时区、服务器时间 |
| GET | `/api/admin/stats/overview` | 今日 / 7 天 / 30 天 PV、UV |
| GET | `/api/admin/stats/trend?days=` | 按天趋势 |
| GET | `/api/admin/stats/pages?days=` | 页面排行 |
| GET | `/api/admin/stats/sources?days=` | 来源域名聚合 |
| GET | `/api/admin/stats/devices?days=` | 设备 / 浏览器 / 系统 |
| GET | `/api/admin/stats/regions?days=` | 省份分布 |
| GET | `/api/admin/stats/realtime?minutes=` | 实时在线与分钟分布 |
| GET/POST/PATCH/DELETE | `/api/admin/rss/sources` | RSS 源管理 |
| POST | `/api/admin/rss/sources/{id}/fetch` | 抓取单个源 |
| POST | `/api/admin/collect?task=` | 手动触发采集 |

## 数据来源

| 栏目 | 来源 | 频率 |
|---|---|---|
| 情报快讯 | 新浪财经 7×24 | 2 分钟 |
| 行情 / 走势 | 新浪财经（伦敦金、沪金、布伦特、纽约原油） | 3 分钟 / 每日 7 点 |
| 国内金价 | 金投网 api.jijinhao.com（11 家品牌首饰金 + 四大行账户金买卖价 + 各行日线/5 分钟分时） | 3 分钟 |
| 各地油价 | 今日油价网（全国分省，汽油价格网兜底） | 6 小时 |
| 羊毛福利 | 值得海淘 | 30 分钟 |
| RSS 文章 | 管理端配置的源（默认少数派、阮一峰、IT之家、开源中国） | 20 分钟 |

## 按 IP 显示本地油价

`GET /api/fuel/local` 的取 IP 顺序：`X-Forwarded-For` → `X-Real-IP` → 直连地址。

- 省份解析使用本地 **ip2region 离线库**（`backend/app/data/ip2region_v4.xdb`，约 11MB），纯内存查询、不发任何外网请求；`py-ip2region` 为官方绑定
- 内网 IP、境外 IP 或识别失败时回退到 `.env` 的 `DEFAULT_PROVINCE`
- 库文件缺失时自动降级为默认省份，不影响启动；可用 `IP2REGION_DB_PATH` 覆盖 v4 库路径
- 默认只内置 IPv4 库：需要支持纯 IPv6 访客时，把 `ip2region_v6.xdb` 放到同目录（或自定义路径同目录）即可自动加载
- **生产部署必须让反向代理透传真实 IP**，否则所有用户都会看到默认省份：

```nginx
location /api/ {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Real-IP $remote_addr;
}
```

## SEO

站点是 Vue SPA，SEO 采用「构建期数据预渲染 + 运行时 head 管理」：

- **构建期预渲染（含真实数据）**：`npm run build` 后自动执行 `frontend/scripts/prerender.mjs`，为 `/`、`/flash`、`/deals`、`/gold`、`/fuel` 生成独立 `index.html`：包含独立 `<title>`、`description`、`keywords`、Open Graph、Twitter Card、canonical、JSON-LD，并把**线上 API 的真实数据**（快讯、金价、油价等）连同「更新时间 / 数据来源」烘焙进正文。不执行 JS 的爬虫（百度、社交分享、SEO 审计工具）可直接读到核心内容。
- **运行时 head 管理**：`frontend/src/seo/head.js` 在路由切换时同步更新上述标签，保证 SPA 内部跳转元信息一致；`/admin` 自动 `noindex,nofollow`。
- **robots.txt / sitemap.xml**：构建时生成到 `dist/`，放行公开页、屏蔽 `/admin` 与 `/api`，并声明 sitemap 地址。

预渲染数据默认取 `VITE_SITE_URL + /api`（可用环境变量 `PRERENDER_API_BASE` 覆盖），因此**构建时线上站点需可访问**；拉取失败会自动降级为仅头部元信息，不阻断构建。静态正文是构建时刻的快照，浏览器端仍由 SPA 拉取实时数据。

站点域名由 `frontend/.env.production` 的 `VITE_SITE_URL` 指定（默认 `https://mlqk.dev`），也可用 Docker 构建参数覆盖：

```bash
docker build --build-arg VITE_SITE_URL=https://mlqk.dev ./frontend
```

> 这是「预渲染快照」而非请求时 SSR：正文随每次构建/部署刷新。若需请求级实时 SSR，需将前端改为 Node SSR 服务，属更大改动。

## 贡献

欢迎 Issue 与 Pull Request。

1. Fork 本仓库并新建分支：`git checkout -b feat/your-feature`
2. 提交前请保持代码风格一致，**不要提交 `backend/.env` 等含密钥的文件**
3. 发起 PR，说明改动背景与验证方式

## 说明

所有数据来自公开信息源，价格与行情以官方发布为准。采集源若调整页面结构，对应采集器需同步修改（`backend/app/services/collectors/`）。

## 许可证

本项目基于 [MIT License](LICENSE) 开源。
