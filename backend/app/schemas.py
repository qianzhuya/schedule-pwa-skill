"""请求 / 响应模型，以及 AI 原始输出的清洗规则。"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from .models import Event

Priority = Literal["高", "中", "低"]

_PRIORITY_ALIASES = {
    "高": "高",
    "high": "高",
    "高优先级": "高",
    "中": "中",
    "medium": "中",
    "normal": "中",
    "中优先级": "中",
    "低": "低",
    "low": "低",
    "低优先级": "低",
}

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_一-龥]+$")


def _clean_username(value: Any) -> str:
    value = str(value or "").strip()
    if not 2 <= len(value) <= 20:
        raise ValueError("用户名需要 2-20 个字符")
    if not _USERNAME_RE.match(value):
        raise ValueError("用户名只能包含中文、字母、数字和下划线")
    return value


def _clean_datetime_value(value: Any) -> Any:
    if isinstance(value, str):
        value = value.strip().replace("/", "-")
        if not value:
            return None
        if " " in value:
            value = value.replace(" ", "T", 1)
    return value


# ---------- 登录 / 注册 ----------
class RegisterRequest(BaseModel):
    username: str
    password: str = Field(min_length=6, max_length=64)

    @field_validator("username", mode="before")
    @classmethod
    def clean_username(cls, value: Any) -> str:
        return _clean_username(value)


class LoginRequest(BaseModel):
    username: str
    password: str = Field(min_length=1, max_length=64)

    @field_validator("username", mode="before")
    @classmethod
    def clean_username(cls, value: Any) -> str:
        return str(value or "").strip()


class UserOut(BaseModel):
    id: int
    username: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- AI 解析 ----------
class ParseRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    timezone: str = Field(default="Asia/Shanghai", max_length=64)

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("日程描述不能为空")
        return value


class AIEvent(BaseModel):
    """校验 DeepSeek 返回的单条日程。"""

    title: str = Field(min_length=1, max_length=80)
    start: datetime
    end: datetime | None = None
    remark: str = Field(default="", max_length=300)
    priority: Priority = "中"

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value: Any) -> str:
        return str(value or "").strip()[:80]

    @field_validator("remark", mode="before")
    @classmethod
    def clean_remark(cls, value: Any) -> str:
        return str(value or "").strip()[:300]

    @field_validator("priority", mode="before")
    @classmethod
    def clean_priority(cls, value: Any) -> str:
        return _PRIORITY_ALIASES.get(str(value or "").strip().lower(), "中")

    @field_validator("start", "end", mode="before")
    @classmethod
    def clean_datetime(cls, value: Any) -> Any:
        return _clean_datetime_value(value)

    @model_validator(mode="after")
    def ensure_time_range(self) -> "AIEvent":
        if not self.title:
            raise ValueError("title 不能为空")
        if self.end is None:
            self.end = self.start + timedelta(hours=1)
            return self

        # 一个带时区、一个不带时区时无法直接比较，直接兜底为 1 小时
        if (self.end.tzinfo is None) != (self.start.tzinfo is None):
            self.end = self.start + timedelta(hours=1)
        elif self.end <= self.start:
            self.end = self.start + timedelta(hours=1)
        return self


class AISchedule(BaseModel):
    events: list[AIEvent] = Field(default_factory=list)


# ---------- 日程 CRUD ----------
class EventInput(AIEvent):
    """手动新建 / 批量导入日程时的请求体，复用 AI 输出的清洗规则。"""


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=80)
    start: datetime | None = None
    end: datetime | None = None
    remark: str | None = Field(default=None, max_length=300)
    priority: Priority | None = None

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value: Any) -> Any:
        if value is None:
            return None
        return str(value).strip()[:80]

    @field_validator("remark", mode="before")
    @classmethod
    def clean_remark(cls, value: Any) -> Any:
        if value is None:
            return None
        return str(value).strip()[:300]

    @field_validator("start", "end", mode="before")
    @classmethod
    def clean_datetime(cls, value: Any) -> Any:
        return _clean_datetime_value(value)


class BulkEventRequest(BaseModel):
    events: list[EventInput] = Field(min_length=1, max_length=200)


class EventOut(BaseModel):
    id: int
    title: str
    start: str
    end: str
    remark: str = ""
    priority: Priority = "中"
    source: str = "manual"

    @classmethod
    def from_model(cls, event: Event) -> "EventOut":
        return cls(
            id=event.id,
            title=event.title,
            start=event.start_at.strftime("%Y-%m-%dT%H:%M:%S"),
            end=event.end_at.strftime("%Y-%m-%dT%H:%M:%S"),
            remark=event.remark or "",
            priority=event.priority if event.priority in ("高", "中", "低") else "中",
            source=event.source or "manual",
        )


class ParseResponse(BaseModel):
    events: list[EventOut]
    summary: str
    count: int


class OcrImportResponse(ParseResponse):
    ocr_text: str = ""
    ocr_line_count: int = 0
