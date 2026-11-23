# 拾光日程后端 —— Hugging Face Spaces (Docker) 运行镜像
# 说明：HF Spaces 只开放 7860 端口，因此镜像内固定监听 7860。
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=7860

WORKDIR /app

# libpq-dev 供 psycopg2 使用；build-essential 覆盖个别包无预编译轮子的情况
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

# Spaces 以非 root 用户运行，必须提前建好可写的数据目录
RUN mkdir -p /app/data && chmod -R 777 /app/data

EXPOSE 7860

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers", "--forwarded-allow-ips=*"]
