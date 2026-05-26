"""解析反馈 API：提交 / 列表 / 删除。"""

import logging
from typing import Optional, List

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, delete as sa_delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.feedback import ParseFeedback
from app.schemas.common import APIResponse

logger = logging.getLogger(__name__)

router = APIRouter()


class FeedbackCreateRequest(BaseModel):
    """提交反馈请求。"""

    source_text: Optional[str] = Field(None, description="原始文本片段")
    ai_result: Optional[str] = Field(None, description="AI 解析结果 JSON 字符串")
    feedback_type: str = Field(..., description="反馈类型: missing / wrong / other")
    correction: Optional[str] = Field(None, description="用户修正内容")


class FeedbackResponse(BaseModel):
    """反馈条目响应。"""

    id: int
    source_text: Optional[str]
    ai_result: Optional[str]
    feedback_type: str
    correction: Optional[str]
    created_at: Optional[str]


@router.post("", response_model=APIResponse[FeedbackResponse])
async def create_feedback(request: FeedbackCreateRequest, db: AsyncSession = Depends(get_db)):
    """提交一条解析反馈。"""
    fb = ParseFeedback(
        source_text=request.source_text,
        ai_result=request.ai_result,
        feedback_type=request.feedback_type,
        correction=request.correction,
    )
    db.add(fb)
    await db.flush()
    await db.refresh(fb)
    return APIResponse.success(data=FeedbackResponse(**fb.to_dict()), message="反馈已提交，感谢！")


@router.get("", response_model=APIResponse[List[FeedbackResponse]])
async def list_feedback(
    feedback_type: Optional[str] = Query(None, description="按反馈类型筛选"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """查询反馈列表。"""
    stmt = select(ParseFeedback).order_by(ParseFeedback.created_at.desc()).limit(limit)
    if feedback_type:
        stmt = stmt.where(ParseFeedback.feedback_type == feedback_type)
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return APIResponse.success(data=[FeedbackResponse(**r.to_dict()) for r in rows])


@router.delete("/{feedback_id}", response_model=APIResponse[None])
async def delete_feedback(feedback_id: int, db: AsyncSession = Depends(get_db)):
    """删除一条反馈。"""
    stmt = sa_delete(ParseFeedback).where(ParseFeedback.id == feedback_id)
    await db.execute(stmt)
    return APIResponse.success(message="已删除")
