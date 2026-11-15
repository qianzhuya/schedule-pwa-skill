"""日程 CRUD：所有查询与写入都按当前登录用户隔离。"""
from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Event, User
from ..schemas import (
    AIEvent,
    BulkEventRequest,
    EventInput,
    EventOut,
    EventUpdate,
)
from ..schedule_utils import event_out, local_naive, persist_events
from ..security import get_current_user
from ..timeutils import resolve_timezone

router = APIRouter(prefix="/api/events", tags=["events"])

_DEFAULT_TZ = resolve_timezone(None)


def _parse_bound(value: str | None, end_of_day: bool = False) -> datetime | None:
    """支持 YYYY-MM-DD 或 ISO 时间；带时区的时间转换成本地时间。"""
    if not value:
        return None
    text = value.strip().replace("/", "-")
    try:
        if len(text) == 10:
            day = datetime.strptime(text, "%Y-%m-%d")
            return day + timedelta(days=1) - timedelta(seconds=1) if end_of_day else day
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail="时间格式应为 YYYY-MM-DD 或 ISO 8601。"
        ) from exc
    return local_naive(parsed, _DEFAULT_TZ)


def _normalize_input(payload: EventInput) -> AIEvent:
    return AIEvent(
        title=payload.title,
        start=local_naive(payload.start, _DEFAULT_TZ),
        end=local_naive(payload.end, _DEFAULT_TZ) if payload.end else None,
        remark=payload.remark,
        priority=payload.priority,
    )


def _get_owned_event(db: Session, user: User, event_id: int) -> Event:
    event = db.scalar(
        select(Event).where(Event.id == event_id, Event.user_id == user.id)
    )
    if event is None:
        raise HTTPException(status_code=404, detail="日程不存在或不属于当前账号。")
    return event


@router.get("", response_model=list[EventOut])
def list_events(
    from_: str | None = Query(default=None, alias="from", max_length=40),
    to: str | None = Query(default=None, max_length=40),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EventOut]:
    start_bound = _parse_bound(from_)
    end_bound = _parse_bound(to, end_of_day=True)

    stmt = select(Event).where(Event.user_id == current_user.id)
    if start_bound is not None:
        stmt = stmt.where(Event.end_at > start_bound)
    if end_bound is not None:
        stmt = stmt.where(Event.start_at <= end_bound)
    stmt = stmt.order_by(Event.start_at, Event.id)

    return [event_out(event) for event in db.scalars(stmt).all()]


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventOut:
    try:
        records = persist_events(db, current_user.id, [_normalize_input(payload)], "manual")
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="日程保存失败，请稍后再试。") from exc
    return event_out(records[0])


@router.post("/bulk", response_model=list[EventOut], status_code=status.HTTP_201_CREATED)
def create_events_bulk(
    payload: BulkEventRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EventOut]:
    normalized = [_normalize_input(item) for item in payload.events]
    try:
        records = persist_events(db, current_user.id, normalized, "import")
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="日程批量导入失败，请稍后再试。") from exc
    return [event_out(event) for event in records]


@router.put("/{event_id}", response_model=EventOut)
def update_event(
    event_id: int,
    payload: EventUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventOut:
    event = _get_owned_event(db, current_user, event_id)
    data = payload.model_dump(exclude_unset=True, exclude_none=True)

    if "title" in data:
        title = str(data["title"] or "").strip()
        if not title:
            raise HTTPException(status_code=422, detail="日程标题不能为空。")
        event.title = title[:120]
    if "remark" in data:
        event.remark = str(data["remark"] or "").strip()[:300]
    if "priority" in data:
        event.priority = data["priority"]

    if "start" in data:
        event.start_at = local_naive(data["start"], _DEFAULT_TZ)
    if "end" in data:
        event.end_at = local_naive(data["end"], _DEFAULT_TZ)

    if event.end_at <= event.start_at:
        if "end" in data:
            # 显式提交的结束时间无效时不能静默改写，否则 API 返回值与用户提交不一致。
            raise HTTPException(status_code=422, detail="结束时间必须晚于开始时间。")
        # 拖拽只改了开始时间时，自动把结束时间顺延 1 小时
        event.end_at = event.start_at + timedelta(hours=1)

    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="日程更新失败，请稍后再试。") from exc

    return event_out(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    event = _get_owned_event(db, current_user, event_id)
    db.delete(event)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="日程删除失败，请��后再试。") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
