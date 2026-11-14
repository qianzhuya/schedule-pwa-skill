"""DeepSeek 调用与 AI 输出校验。密钥只在本文件中通过服务端配置使用。"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from typing import Any

import httpx
from pydantic import ValidationError

from .config import settings
from .prompt import (
    SYSTEM_PROMPT,
    TIMETABLE_SYSTEM_PROMPT,
    build_timetable_prompt,
    build_user_prompt,
)
from .schemas import AISchedule
from .timeutils import resolve_timezone

logger = logging.getLogger(__name__)


class ScheduleServiceError(Exception):
    """可以安全返回给前端的业务错误。"""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _strip_code_fence(content: str) -> str:
    text = content.strip().lstrip("﻿")
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _extract_json(content: str) -> Any:
    """优先直接解析；模型偶尔加解释时，再截取首个 JSON 对象/数组。"""
    text = _strip_code_fence(content)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    for opening, closing in (("{", "}"), ("[", "]")):
        start = text.find(opening)
        end = text.rfind(closing)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise ScheduleServiceError("AI 没有返回有效的 JSON 日程，请换个说法再试一次。", 422)


def _normalize_shape(data: Any) -> dict[str, Any]:
    """兼容模型返回数组或单条事件的少数情况。"""
    if isinstance(data, list):
        return {"events": data}
    if isinstance(data, dict):
        if isinstance(data.get("events"), list):
            return data
        if "title" in data and "start" in data:
            return {"events": [data]}
        for key in ("schedule", "data", "result"):
            nested = data.get(key)
            if isinstance(nested, list):
                return {"events": nested}
    return {"events": []}


async def request_schedule(
    message: str, timezone: str, kind: str = "text"
) -> AISchedule:
    """调用 DeepSeek，返回通过校验的日程列表。

    kind="text" 解析自然语言；kind="timetable" 解析课表 OCR 文字。
    """
    if not settings.deepseek_api_key:
        raise ScheduleServiceError(
            "服务端还没有配置 DEEPSEEK_API_KEY，请先在 backend/.env 中填写。",
            503,
        )

    now = datetime.now(resolve_timezone(timezone))

    if kind == "timetable":
        system_prompt = TIMETABLE_SYSTEM_PROMPT
        user_prompt = build_timetable_prompt(message, now, timezone)
        max_tokens = 8000
    else:
        system_prompt = SYSTEM_PROMPT
        user_prompt = build_user_prompt(message, now, timezone)
        max_tokens = 4000

    payload = {
        "model": settings.deepseek_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=settings.deepseek_timeout) as client:
            response = await client.post(
                f"{settings.deepseek_api_base}/chat/completions",
                headers=headers,
                json=payload,
            )
    except httpx.TimeoutException as exc:
        raise ScheduleServiceError("AI 服务响应超时，请稍后再试。", 504) from exc
    except httpx.HTTPError as exc:
        logger.warning("DeepSeek request failed: %s", exc)
        raise ScheduleServiceError("无法连接 AI 服务，请检查后端网络。", 502) from exc

    if response.status_code != 200:
        logger.warning(
            "DeepSeek returned status=%s body=%s",
            response.status_code,
            response.text[:600],
        )
        if response.status_code in (401, 403):
            raise ScheduleServiceError("AI 服务鉴权失败，请检查服务端密钥。", 502)
        if response.status_code == 429:
            raise ScheduleServiceError("AI 服务比较忙，请稍后再试。", 503)
        raise ScheduleServiceError("AI 服务暂时不可用，请稍后再试。", 502)

    try:
        body = response.json()
        content = body["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise TypeError("empty content")
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("Unexpected DeepSeek response: %s", response.text[:600])
        raise ScheduleServiceError("AI 返回内容为空，请稍后再试。", 502) from exc

    data = _normalize_shape(_extract_json(content))
    try:
        return AISchedule.model_validate(data)
    except ValidationError as exc:
        logger.warning("AI schedule failed validation: %s\nraw=%s", exc, content[:1200])
        raise ScheduleServiceError(
            "AI 返回的日程格式不正确，请换个说法再试一次。", 422
        ) from exc
