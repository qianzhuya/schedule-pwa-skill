"""FastAPI 入口：注册鉴权 / 日程 / AI 路由，初始化 SQLite 数据库。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers import ai, auth, events

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if settings.using_default_jwt_secret:
        logger.warning(
            "JWT_SECRET 正在使用默认值，部署到公网前请务必在 backend/.env 中修改。"
        )
    logger.info("Database ready (%s)", settings.database_url.split(":", 1)[0])
    yield


app = FastAPI(
    title="拾光日程 API",
    description="用户登录、日程持久化、AI 文字解析与课表图片 OCR 导入。",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins or ["http://localhost:5173"],
    allow_origin_regex=settings.allowed_origin_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(ai.router)


@app.get("/")
async def root() -> dict:
    return {"service": "拾光日程 API", "docs": "/docs", "health": "/api/health"}


@app.get("/health")
def health_check() -> dict:
    """Railway / 反向代理探活用，返回最简结果，不依赖数据库或外部服务。"""
    return {"status": "ok"}


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "model": settings.deepseek_model,
        "key_configured": bool(settings.deepseek_api_key),
        "ocr_configured": settings.ocr_configured,
        "database": settings.database_url.split(":", 1)[0],
    }
