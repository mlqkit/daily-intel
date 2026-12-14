# 前端镜像：多阶段构建，产物交给容器内 nginx 托管
FROM node:22-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
# 站点对外域名：用于 canonical / OG / sitemap / robots（构建期烘焙）
ARG VITE_SITE_URL=https://mlqk.dev
ENV VITE_SITE_URL=$VITE_SITE_URL
RUN npm run build

FROM nginx:1.27-alpine
# 覆盖默认站点配置：托管 dist + 反代 /api
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
