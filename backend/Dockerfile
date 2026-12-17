# 后端镜像：FastAPI + APScheduler（必须常驻单实例运行）
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

# tzdata：代码里会 time.tzset() 并按 TZ_NAME 计算，slim 镜像默认没有时区库
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 先装依赖，利用镜像层缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY topsdk ./topsdk

EXPOSE 8000

# 只用 1 个 worker：APScheduler 是进程内调度，多 worker 会重复采集
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
