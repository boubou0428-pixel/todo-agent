"""Member 相关的 Pydantic Schema。"""

from typing import Optional
from pydantic import BaseModel, Field


class MemberCreate(BaseModel):
    """创建成员请求。"""

    name: str = Field(..., min_length=1, max_length=100, description="成员姓名")
    wecom_id: Optional[str] = Field(None, description="企业微信 ID")


class MemberUpdate(BaseModel):
    """更新成员请求。"""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    wecom_id: Optional[str] = None


class MemberResponse(BaseModel):
    """成员响应。"""

    id: int
    name: str
    wecom_id: Optional[str] = None

    class Config:
        from_attributes = True
