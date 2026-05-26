"""Task ORM 模型。"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, Text, DateTime, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Task(Base):
    """待办任务数据表。"""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False, comment="任务标题")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="任务描述")
    assignee: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, comment="负责人")
    due_date: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, comment="截止日期 ISO8601")
    priority: Mapped[str] = mapped_column(String(20), default="medium", comment="优先级: low/medium/high")
    status: Mapped[str] = mapped_column(String(20), default="idea", comment="状态: idea/todo/in_progress/done")
    source: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, comment="来源: meeting/quick_note/manual")
    source_detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="来源详情")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0", comment="排序权重，值越小越靠前")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间"
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="完成时间"
    )

    def to_dict(self) -> dict:
        """转换为字典。"""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "assignee": self.assignee,
            "due_date": self.due_date,
            "priority": self.priority,
            "status": self.status,
            "source": self.source,
            "source_detail": self.source_detail,
            "sort_order": self.sort_order,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
