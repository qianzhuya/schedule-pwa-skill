"""SQLite + SQLAlchemy 初始化。数据库文件默认保存在 backend/data/shiguang.db。"""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings

# SQLite 文件所在目录需要提前存在
if settings.database_url.startswith("sqlite:///"):
    from pathlib import Path

    db_path = Path(settings.database_url.removeprefix("sqlite:///"))
    db_path.parent.mkdir(parents=True, exist_ok=True)

_is_sqlite = settings.database_url.startswith("sqlite")
engine_url = settings.database_url
if engine_url.startswith("postgresql://"):
    # Keep the driver aligned with requirements.txt even when SQLAlchemy defaults change.
    engine_url = "postgresql+psycopg2://" + engine_url[len("postgresql://") :]

engine = create_engine(
    engine_url,
    connect_args={"check_same_thread": False, "timeout": 15} if _is_sqlite else {},
    pool_pre_ping=True,
)


if _is_sqlite:

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """建表；已存在的表不会被修改，适合课设 / 演示项目。"""
    from . import models  # noqa: F401  确保模型已经注册到 Base.metadata

    Base.metadata.create_all(bind=engine)
