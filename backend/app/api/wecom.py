"""企业微信 API：Webhook 回调 + 消息查询。"""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.task import TaskResponse
from app.schemas.common import APIResponse
from app.services.wecom_service import WecomService
from app.services.task_service import TaskService

router = APIRouter()


@router.post("/webhook", response_model=APIResponse[None])
async def wecom_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """接收企业微信回调消息。"""
    try:
        body = await request.body()
        headers = dict(request.headers)
        result = await WecomService.handle_incoming(body, headers, db)
        return APIResponse.success(data=result)
    except ValueError as e:
        return APIResponse.error(code=3002, message=f"企微回调验证失败: {str(e)}")
    except Exception as e:
        return APIResponse.error(code=3001, message=f"企微消息处理失败: {str(e)}")


@router.get("/query", response_model=APIResponse[list[TaskResponse]])
async def wecom_query(
    assignee: str = Query(..., description="查询人姓名"),
    status: str = Query(None, description="状态筛选"),
    db: AsyncSession = Depends(get_db),
):
    """查询某人的待办任务（供企微指令查询）。"""
    from app.schemas.task import TaskFilter
    task_filter = TaskFilter(assignee=assignee, status=status)
    tasks = await TaskService.list_tasks(db, task_filter)
    return APIResponse.success(data=[TaskResponse(**t.to_dict()) for t in tasks])


@router.post("/notify/{task_id}", response_model=APIResponse[None])
async def wecom_notify(task_id: int, db: AsyncSession = Depends(get_db)):
    """通过企业微信发送任务通知。"""
    task = await TaskService.get_task(db, task_id)
    if task is None:
        return APIResponse.error(code=1002, message="任务不存在")
    try:
        await WecomService.send_task_notification(task)
        return APIResponse.success(message="通知发送成功")
    except Exception as e:
        return APIResponse.error(code=3001, message=f"企微发送失败: {str(e)}")
