"""ScanLog ORM 模型：记录已扫描处理的文件，避免重复解析。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Text, DateTime, Integer, Float, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ScanLog(Base):
    """扫描日志表：记录每个文件的处理状态。"""

    __tablename__ = "scan_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    filepath: Mapped[str] = mapped_column(String(500), nullable=False, comment="文件完整路径")
    filename: Mapped[str] = mapped_column(String(255), nullable=False, comment="文件名")
    file_type: Mapped[str] = mapped_column(String(20), nullable=False, comment="文件类型: audio/text")
    directory: Mapped[str] = mapped_column(String(500), nullable=False, comment="所属监控目录")
    status: Mapped[str] = mapped_column(String(20), default="pending", comment="处理状态: pending/processing/parsed/failed")
    file_size_mb: Mapped[Optional[float]] = mapped_column(Float, nullable=True, comment="文件大小(MB)")
    transcript: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="转写/读取的文本")
    tasks_count: Mapped[int] = mapped_column(Integer, default=0, comment="提取的任务数")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="错误信息")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, comment="处理完成时间")

    def to_dict(self) -> dict:
        """转换为字典。"""
        return {
            "id": self.id,
            "filepath": self.filepath,
            "filename": self.filename,
            "file_type": self.file_type,
            "directory": self.directory,
            "status": self.status,
            "file_size_mb": self.file_size_mb,
            "tasks_count": self.tasks_count,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "processed_at": self.processed_at.isoformat() if self.processed_at else None,
        }
