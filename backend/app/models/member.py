"""Member ORM 模型。"""

from typing import Optional

from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Member(Base):
    """团队成员数据表。"""

    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, comment="成员姓名")
    wecom_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, comment="企业微信 ID")

    def to_dict(self) -> dict:
        """转换为字典。"""
        return {
            "id": self.id,
            "name": self.name,
            "wecom_id": self.wecom_id,
        }
