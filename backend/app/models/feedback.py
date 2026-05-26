"""ParseFeedback ORM 模型 — 记录用户对 AI 解析结果的反馈。"""

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ParseFeedback(Base):
    """解析反馈数据表。"""

    __tablename__ = "parse_feedback"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="原始文本（会议纪要内容片段）")
    ai_result: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="AI 解析结果 JSON")
    feedback_type: Mapped[str] = mapped_column(String(20), nullable=False, comment="反馈类型: missing/wrong/other")
    correction: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="用户修正内容")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), comment="创建时间"
    )

    def to_dict(self) -> dict:
        """转换为字典。"""
        return {
            "id": self.id,
            "source_text": self.source_text,
            "ai_result": self.ai_result,
            "feedback_type": self.feedback_type,
            "correction": self.correction,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
