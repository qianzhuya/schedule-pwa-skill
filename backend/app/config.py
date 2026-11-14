"""从环境变量 / backend/.env 读取运行配置。"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
load_dotenv(BASE_DIR / ".env")


def _parse_origins(raw: str) -> list[str]:
    return [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]


class Settings:
    def __init__(self) -> None:
        # DeepSeek 配置只存在于服务端，前端永远拿不到密钥
        self.deepseek_api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
        self.deepseek_api_base = os.getenv(
            "DEEPSEEK_API_BASE", "https://api.deepseek.com/v1"
        ).strip().rstrip("/")
        self.deepseek_model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip()
        self.deepseek_timeout = float(os.getenv("DEEPSEEK_TIMEOUT", "45"))

        self.default_timezone = os.getenv("DEFAULT_TIMEZONE", "Asia/Shanghai").strip()
        # 课表按周展开，单次最多返回的日程数比普通文本解析更大
        self.max_events = int(os.getenv("MAX_EVENTS", "120"))

        # 允许跨域的前端地址，逗号分隔；部署后记得加上 Pages 域名
        self.allowed_origins = _parse_origins(
            os.getenv(
                "ALLOWED_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,https://localhost,capacitor://localhost",
            )
        )
        # 可选：为正则匹配的域名放行，例如 Cloudflare Pages 预览域名
        self.allowed_origin_regex = os.getenv("ALLOWED_ORIGIN_REGEX", "").strip() or None

        # ---------- 数据库 ----------
        default_db = DATA_DIR / "shiguang.db"
        database_url = os.getenv(
            "DATABASE_URL", f"sqlite:///{default_db.as_posix()}"
        ).strip()
        # Render 早期提供的连接串是 postgres://，SQLAlchemy 2 只接受 postgresql://
        if database_url.startswith("postgres://"):
            database_url = "postgresql://" + database_url[len("postgres://") :]
        self.database_url = database_url

        # ---------- 登录鉴权 ----------
        self.jwt_secret = os.getenv("JWT_SECRET", "").strip() or "shiguang-dev-secret-change-me"
        self.jwt_algorithm = "HS256"
        self.jwt_expire_days = int(os.getenv("JWT_EXPIRE_DAYS", "30"))

        # ---------- 百度 OCR ----------
        self.baidu_ocr_api_key = os.getenv("BAIDU_OCR_API_KEY", "").strip()
        self.baidu_ocr_secret_key = os.getenv("BAIDU_OCR_SECRET_KEY", "").strip()
        self.baidu_ocr_endpoint = os.getenv(
            "BAIDU_OCR_ENDPOINT",
            "https://aip.baidubce.com/rest/2.0/ocr/v1/accurate_basic",
        ).strip()
        self.baidu_ocr_timeout = float(os.getenv("BAIDU_OCR_TIMEOUT", "30"))
        self.max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "3"))
        self.max_upload_bytes = self.max_upload_mb * 1024 * 1024

    @property
    def ocr_configured(self) -> bool:
        return bool(self.baidu_ocr_api_key and self.baidu_ocr_secret_key)

    @property
    def using_default_jwt_secret(self) -> bool:
        return self.jwt_secret == "shiguang-dev-secret-change-me"


settings = Settings()
