"""WatchDirectory ORM 模型：存储监控目录配置。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import String, DateTime, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class WatchDirectory(Base):
    """监控目录配置表。"""

    __tablename__ = "watch_directories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    path: Mapped[str] = mapped_column(String(500), nullable=False, unique=True, comment="目录路径")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    recursive: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否递归扫描子目录")
    auto_parse: Mapped[bool] = mapped_column(Boolean, default=True, comment="发现新文件后是否自动解析")
    last_scanned_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, comment="上次扫描时间")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")

    def to_dict(self) -> dict:
        """转换为字典。"""
        return {
            "id": self.id,
            "path": self.path,
            "enabled": self.enabled,
            "recursive": self.recursive,
            "auto_parse": self.auto_parse,
            "last_scanned_at": self.last_scanned_at.isoformat() if self.last_scanned_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
