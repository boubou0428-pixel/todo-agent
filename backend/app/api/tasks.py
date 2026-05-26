"""任务 CRUD + PATCH 状态 + DELETE API。"""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse, TaskFilter, ReorderRequest
from app.schemas.common import APIResponse
from app.services.task_service import TaskService

router = APIRouter()


@router.get("", response_model=APIResponse[list[TaskResponse]])
async def list_tasks(
    status: Optional[str] = Query(None, description="状态筛选"),
    assignee: Optional[str] = Query(None, description="负责人筛选"),
    priority: Optional[str] = Query(None, description="优先级筛选"),
    source: Optional[str] = Query(None, description="来源筛选"),
    due_before: Optional[str] = Query(None, description="截止日期早于"),
    due_after: Optional[str] = Query(None, description="截止日期晚于"),
    db: AsyncSession = Depends(get_db),
):
    """获取任务列表，支持筛选。"""
    task_filter = TaskFilter(
        status=status,
        assignee=assignee,
        priority=priority,
        source=source,
        due_before=due_before,
        due_after=due_after,
    )
    tasks = await TaskService.list_tasks(db, task_filter)
    return APIResponse.success(data=[TaskResponse(**t.to_dict()) for t in tasks])


@router.get("/{task_id}", response_model=APIResponse[TaskResponse])
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """获取单个任务详情。"""
    task = await TaskService.get_task(db, task_id)
    if task is None:
        return APIResponse.error(code=1002, message="任务不存在")
    return APIResponse.success(data=TaskResponse(**task.to_dict()))


@router.post("", response_model=APIResponse[TaskResponse])
async def create_task(task_create: TaskCreate, db: AsyncSession = Depends(get_db)):
    """创建任务。"""
    # 如果没有截止日期，强制设为 idea 状态
    if not task_create.due_date and task_create.status != "idea":
        task_create.status = "idea"
    task = await TaskService.create_task(db, task_create)
    return APIResponse.success(data=TaskResponse(**task.to_dict()))


@router.put("/{task_id}", response_model=APIResponse[TaskResponse])
async def update_task(task_id: int, task_update: TaskUpdate, db: AsyncSession = Depends(get_db)):
    """更新任务。"""
    task = await TaskService.update_task(db, task_id, task_update)
    if task is None:
        return APIResponse.error(code=1002, message="任务不存在")
    return APIResponse.success(data=TaskResponse(**task.to_dict()))


@router.patch("/{task_id}/status", response_model=APIResponse[TaskResponse])
async def patch_task_status(
    task_id: int,
    status: str = Query(..., description="目标状态"),
    db: AsyncSession = Depends(get_db),
):
    """更新任务状态（含流转校验）。"""
    task = await TaskService.patch_status(db, task_id, status)
    if task is None:
        return APIResponse.error(code=1002, message="任务不存在或状态流转不合法")
    return APIResponse.success(data=TaskResponse(**task.to_dict()))


@router.delete("/{task_id}", response_model=APIResponse[None])
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """删除任务。"""
    success = await TaskService.delete_task(db, task_id)
    if not success:
        return APIResponse.error(code=1002, message="任务不存在")
    return APIResponse.success(message="删除成功")


@router.patch("/reorder", response_model=APIResponse[None])
async def reorder_tasks(request: ReorderRequest, db: AsyncSession = Depends(get_db)):
    """批量更新任务排序。"""
    items = [{"id": item.id, "sort_order": item.sort_order} for item in request.items]
    updated = await TaskService.reorder_tasks(db, items)
    return APIResponse.success(message=f"已更新 {updated} 条任务排序")
