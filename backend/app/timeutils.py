"""时区解析：优先使用请求时区，缺失时退回默认时区或系统时区。"""
from __future__ import annotations

from datetime import datetime, timezone, tzinfo
from zoneinfo import ZoneInfo

from .config import settings


def resolve_timezone(name: str | None) -> tzinfo:
    for candidate in (name, settings.default_timezone):
        if not candidate:
            continue
        try:
            return ZoneInfo(candidate)
        except Exception:
            continue
    return datetime.now().astimezone().tzinfo or timezone.utc


def timezone_name(tz: tzinfo) -> str:
    return getattr(tz, "key", None) or settings.default_timezone
