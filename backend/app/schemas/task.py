"""Task 相关的 Pydantic Schema。"""

from typing import Optional
from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    """创建任务请求。"""

    title: str = Field(..., min_length=1, max_length=255, description="任务标题")
    description: Optional[str] = Field(None, description="任务描述")
    assignee: Optional[str] = Field(None, description="负责人")
    due_date: Optional[str] = Field(None, description="截止日期 ISO8601")
    priority: str = Field("medium", description="优先级: low/medium/high")
    status: str = Field("idea", description="状态: idea/todo/in_progress/done")
    source: Optional[str] = Field(None, description="来源: meeting/quick_note/manual")
    source_detail: Optional[str] = Field(None, description="来源详情")
    sort_order: int = Field(0, description="排序权重")


class TaskUpdate(BaseModel):
    """更新任务请求。"""

    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    assignee: Optional[str] = None
    due_date: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    sort_order: Optional[int] = None


class TaskResponse(BaseModel):
    """任务响应。"""

    id: int
    title: str
    description: Optional[str] = None
    assignee: Optional[str] = None
    due_date: Optional[str] = None
    priority: str = "medium"
    status: str = "idea"
    source: Optional[str] = None
    source_detail: Optional[str] = None
    sort_order: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None

    class Config:
        from_attributes = True


class TaskFilter(BaseModel):
    """任务筛选参数。"""

    status: Optional[str] = None
    assignee: Optional[str] = None
    priority: Optional[str] = None
    source: Optional[str] = None
    due_before: Optional[str] = None
    due_after: Optional[str] = None


class ParsedTaskItem(BaseModel):
    """LLM 解析出的单个任务项。"""

    title: str = Field(..., description="任务标题")
    description: Optional[str] = Field(None, description="任务描述")
    assignee: Optional[str] = Field(None, description="负责人")
    due_date: Optional[str] = Field(None, description="截止日期")
    priority: str = Field("medium", description="优先级")


class ParseResult(BaseModel):
    """LLM 解析结果。"""

    tasks: list[ParsedTaskItem] = Field(default_factory=list, description="解析出的任务列表")


class ReorderItem(BaseModel):
    """单个任务排序项。"""

    id: int = Field(..., description="任务 ID")
    sort_order: int = Field(..., description="排序权重")


class ReorderRequest(BaseModel):
    """批量排序请求。"""

    items: list[ReorderItem] = Field(..., min_length=1, description="排序项列表")
