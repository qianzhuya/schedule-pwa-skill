"""AI 相关接口：文字解析日程、课表图片 OCR 导入。"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deepseek_client import ScheduleServiceError, request_schedule
from ..models import User
from ..ocr_client import OcrServiceError, recognize_text
from ..schemas import (
    OcrImportResponse,
    ParseRequest,
    ParseResponse,
)
from ..schedule_utils import build_summary, event_out, normalize_events, persist_events
from ..security import get_current_user
from ..timeutils import resolve_timezone, timezone_name

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["ai"])

_ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/bmp",
}


@router.post("/parse-schedule", response_model=ParseResponse)
async def parse_schedule(
    payload: ParseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ParseResponse:
    tz = resolve_timezone(payload.timezone)
    tz_name = timezone_name(tz)

    try:
        schedule = await request_schedule(payload.message, tz_name)
    except ScheduleServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    events = normalize_events(schedule, tz)
    try:
        records = persist_events(db, current_user.id, events, "ai")
    except SQLAlchemyError as exc:
        logger.exception("Failed to persist AI events")
        raise HTTPException(status_code=500, detail="日程保存失败，请稍后再试。") from exc

    outputs = [event_out(record) for record in records]
    logger.info(
        "Parsed schedule: user=%s input=%r events=%d timezone=%s",
        current_user.id,
        payload.message[:80],
        len(outputs),
        tz_name,
    )
    return ParseResponse(
        events=outputs,
        summary=build_summary(outputs),
        count=len(outputs),
    )


@router.post("/ocr/import-schedule", response_model=OcrImportResponse)
async def import_schedule_from_image(
    file: UploadFile = File(...),
    timezone: str = Form(default="Asia/Shanghai", max_length=64),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OcrImportResponse:
    content_type = (file.content_type or "").lower()
    if content_type not in _ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=415,
            detail="只支持 JPG、PNG、WEBP、BMP 格式的课表图片。",
        )

    try:
        image_bytes = await file.read(settings.max_upload_bytes + 1)
    finally:
        await file.close()

    if not image_bytes:
        raise HTTPException(status_code=400, detail="图片内容为空，请重新选择。")
    if len(image_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"图片不能超过 {settings.max_upload_mb}MB，请压缩后再上传。",
        )

    try:
        ocr_text, ocr_line_count = await recognize_text(image_bytes)
    except OcrServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    if len(ocr_text.replace("\n", "").replace(" ", "")) < 4:
        raise HTTPException(
            status_code=422,
            detail="图片里没有识别到清晰的文字，请换一张更清楚、正对课表的照片。",
        )

    tz = resolve_timezone(timezone)
    tz_name = timezone_name(tz)

    try:
        schedule = await request_schedule(ocr_text, tz_name, kind="timetable")
    except ScheduleServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    events = normalize_events(schedule, tz)
    try:
        records = persist_events(db, current_user.id, events, "ocr")
    except SQLAlchemyError as exc:
        logger.exception("Failed to persist OCR events")
        raise HTTPException(status_code=500, detail="课表保存失败，请稍后再试。") from exc

    outputs = [event_out(record) for record in records]
    if outputs:
        summary = build_summary(outputs, label="已从图片导入", tail="已加入你的课表。")
    else:
        summary = (
            "图片识别成功，但没有提取到可用的课程安排。"
            "请确认上传的是课表图片，或换一张更清晰的版本。"
        )

    logger.info(
        "OCR import: user=%s lines=%d events=%d timezone=%s",
        current_user.id,
        ocr_line_count,
        len(outputs),
        tz_name,
    )

    return OcrImportResponse(
        events=outputs,
        summary=summary,
        count=len(outputs),
        ocr_text=ocr_text[:4000],
        ocr_line_count=ocr_line_count,
    )
