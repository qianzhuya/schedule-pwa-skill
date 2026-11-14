"""AI 结果清洗、汇总文案与日程落库的公共逻辑。"""
from __future__ import annotations

from datetime import datetime, timedelta, tzinfo

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .config import settings
from .models import Event
from .schemas import AIEvent, AISchedule, EventOut


def local_naive(value: datetime, tz: tzinfo) -> datetime:
    """带时区的时间转换到用户时区后去掉 tzinfo；无时区的时间按本地时间处理。"""
    if value.tzinfo is not None:
        return value.astimezone(tz).replace(tzinfo=None)
    return value


def normalize_events(schedule: AISchedule, tz: tzinfo) -> list[AIEvent]:
    """统一成用户本地时间、补齐结束时间、去重并排序。"""
    results: list[AIEvent] = []
    seen: set[tuple[str, str]] = set()

    for item in schedule.events[: settings.max_events]:
        start = local_naive(item.start, tz)
        end = local_naive(item.end, tz) if item.end else start + timedelta(hours=1)
        if end <= start:
            end = start + timedelta(hours=1)

        key = (item.title, start.isoformat())
        if key in seen:
            continue
        seen.add(key)

        results.append(
            AIEvent(
                title=item.title,
                start=start,
                end=end,
                remark=item.remark,
                priority=item.priority,
            )
        )

    results.sort(key=lambda event: event.start)
    return results


def event_out(event: Event) -> EventOut:
    return EventOut.from_model(event)


def persist_events(
    db: Session, user_id: int, events: list[AIEvent], source: str
) -> list[Event]:
    """把清洗后的日程写入数据库，返回带 id 的记录。"""
    records = [
        Event(
            user_id=user_id,
            title=item.title,
            start_at=item.start,
            end_at=item.end,
            remark=item.remark,
            priority=item.priority,
            source=source,
        )
        for item in events
    ]
    if not records:
        return []

    db.add_all(records)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    return records


def _date_text(event: AIEvent | EventOut) -> str:
    value = event.start
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    return str(value)[:10]


def build_summary(
    events: list[AIEvent] | list[EventOut],
    label: str = "已识别",
    tail: str = "已同步到日历。",
) -> str:
    if not events:
        return "没有识别到明确的日程，请补充日期、时间或具体事项后再试一次。"

    dates = sorted({_date_text(event) for event in events})
    if len(dates) == 1:
        date_text = datetime.strptime(dates[0], "%Y-%m-%d").strftime("%m月%d日")
    else:
        start = datetime.strptime(dates[0], "%Y-%m-%d").strftime("%m月%d日")
        end = datetime.strptime(dates[-1], "%Y-%m-%d").strftime("%m月%d日")
        date_text = f"{start} – {end}"

    return f"{label} {len(events)} 个日程（{date_text}），{tail}"
