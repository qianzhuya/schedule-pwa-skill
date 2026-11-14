"""百度 OCR 调用（REST 直连，不依赖 baidu-aip SDK）。

流程：先用 API Key / Secret Key 换取 access_token（缓存到过期），
再把图片 base64 后 POST 到 OCR 接口，最后把识别结果按行拼接成纯文本，
交给 DeepSeek 的课表解析提示词处理。
"""
from __future__ import annotations

import asyncio
import base64
import logging
import time

import httpx

from .config import settings

logger = logging.getLogger(__name__)

TOKEN_URL = "https://aip.baidubce.com/oauth/2.0/token"

_token_lock = asyncio.Lock()
_access_token: str | None = None
_token_expires_at = 0.0

_ERROR_MESSAGES: dict[int, tuple[str, int]] = {
    17: ("百度 OCR 今日免费额度已用完，请明天再试或更换账号。", 503),
    18: ("百度 OCR 请求过于频繁，请稍后再试。", 503),
    19: ("百度 OCR 请求总量超出限额。", 503),
    100: ("百度 OCR 参数错误，请确认图片格式后重试。", 422),
    110: ("百度 OCR 鉴权失败，请检查服务端 API Key / Secret Key。", 502),
    111: ("百度 OCR 鉴权失败，请检查服务端 API Key / Secret Key。", 502),
    216: ("百度 OCR 服务调用受限，请稍后再试。", 502),
    282: ("图片尺寸或格式不符合要求，请换一张清晰的课表图片。", 422),
    283: ("图片内容为空，请重新拍照上传。", 422),
}


class OcrServiceError(Exception):
    """可以安全返回给前端的 OCR 业务错误。"""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


async def _fetch_token(client: httpx.AsyncClient) -> tuple[str, int]:
    try:
        response = await client.post(
            TOKEN_URL,
            params={
                "grant_type": "client_credentials",
                "client_id": settings.baidu_ocr_api_key,
                "client_secret": settings.baidu_ocr_secret_key,
            },
        )
    except httpx.TimeoutException as exc:
        raise OcrServiceError("百度 OCR 鉴权超时，请稍后再试。", 504) from exc
    except httpx.HTTPError as exc:
        logger.warning("Baidu OCR token request failed: %s", exc)
        raise OcrServiceError("无法连接百度 OCR 服务，请检查后端网络。", 502) from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise OcrServiceError("百度 OCR 鉴权返回异常，请检查密钥配置。", 502) from exc

    token = data.get("access_token")
    if not token:
        logger.warning("Baidu OCR token error: %s", str(data)[:400])
        raise OcrServiceError(
            "百度 OCR 鉴权失败，请检查 BAIDU_OCR_API_KEY / BAIDU_OCR_SECRET_KEY。",
            502,
        )

    expires_in = int(data.get("expires_in") or 2_592_000)
    return token, expires_in


async def _get_access_token(client: httpx.AsyncClient, force_refresh: bool = False) -> str:
    global _access_token, _token_expires_at

    if not force_refresh and _access_token and time.monotonic() < _token_expires_at:
        return _access_token

    async with _token_lock:
        if not force_refresh and _access_token and time.monotonic() < _token_expires_at:
            return _access_token

        token, expires_in = await _fetch_token(client)
        _access_token = token
        # 提前 60 秒过期，避免临界点失败
        _token_expires_at = time.monotonic() + max(expires_in - 60, 60)
        return token


def _join_words(payload: dict) -> list[str]:
    lines: list[str] = []
    for item in payload.get("words_result") or []:
        if isinstance(item, dict):
            text = str(item.get("words") or "").strip()
            if text:
                lines.append(text)
    return lines


async def recognize_text(image_bytes: bytes) -> tuple[str, int]:
    """识别图片文字，返回 (按行拼接的文本, 行数)。"""
    if not settings.ocr_configured:
        raise OcrServiceError(
            "服务端还没有配置百度 OCR，请先在 backend/.env 中填写 "
            "BAIDU_OCR_API_KEY 和 BAIDU_OCR_SECRET_KEY。",
            503,
        )

    encoded = base64.b64encode(image_bytes).decode("ascii")
    form = {
        "image": encoded,
        "detect_direction": "true",
    }
    if "general_basic" in settings.baidu_ocr_endpoint:
        form["language_type"] = "CHN_ENG"

    async with httpx.AsyncClient(timeout=settings.baidu_ocr_timeout) as client:
        token = await _get_access_token(client)

        response = None
        for attempt in range(2):
            try:
                response = await client.post(
                    settings.baidu_ocr_endpoint,
                    params={"access_token": token},
                    data=form,
                )
            except httpx.TimeoutException as exc:
                raise OcrServiceError("百度 OCR 识别超时，请换一张图片再试。", 504) from exc
            except httpx.HTTPError as exc:
                logger.warning("Baidu OCR request failed: %s", exc)
                raise OcrServiceError("无法连接百度 OCR 服务，请检查后端网络。", 502) from exc

            try:
                payload = response.json()
            except ValueError as exc:
                raise OcrServiceError("百度 OCR 返回内容异常，请稍后再试。", 502) from exc

            error_code = int(payload.get("error_code") or 0)
            if error_code == 0:
                break
            # token 过期：强制刷新后再试一次
            if error_code in (110, 111) and attempt == 0:
                token = await _get_access_token(client, force_refresh=True)
                continue

            logger.warning(
                "Baidu OCR error: code=%s msg=%s", error_code, payload.get("error_msg")
            )
            message, status_code = _ERROR_MESSAGES.get(
                error_code,
                (f"百度 OCR 识别失败（错误码 {error_code}），请稍后再试。", 502),
            )
            raise OcrServiceError(message, status_code)

        if response is None:
            raise OcrServiceError("百度 OCR 没有返回结果，请稍后再试。", 502)

        lines = _join_words(payload)
        return "\n".join(lines), len(lines)
