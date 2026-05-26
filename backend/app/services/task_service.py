"""任务服务层：CRUD + 状态流转 + 想法转任务 + 筛选。"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate, TaskFilter


# 合法状态流转映射
VALID_TRANSITIONS: dict[str, list[str]] = {
    "idea": ["todo"],
    "todo": ["in_progress", "idea"],
    "in_progress": ["done"],
    "done": [],
}


class TaskService:
    """任务业务逻辑。"""

    @staticmethod
    async def list_tasks(db: AsyncSession, task_filter: TaskFilter) -> list[Task]:
        """根据筛选条件获取任务列表。"""
        query = select(Task)

        conditions = []
        if task_filter.status:
            conditions.append(Task.status == task_filter.status)
        if task_filter.assignee:
            conditions.append(Task.assignee == task_filter.assignee)
        if task_filter.priority:
            conditions.append(Task.priority == task_filter.priority)
        if task_filter.source:
            conditions.append(Task.source == task_filter.source)
        if task_filter.due_before:
            conditions.append(Task.due_date <= task_filter.due_before)
        if task_filter.due_after:
            conditions.append(Task.due_date >= task_filter.due_after)

        if conditions:
            query = query.where(and_(*conditions))

        query = query.order_by(Task.sort_order.asc(), Task.created_at.desc())
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def get_task(db: AsyncSession, task_id: int) -> Optional[Task]:
        """获取单个任务。"""
        result = await db.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def create_task(db: AsyncSession, task_create: TaskCreate) -> Task:
        """创建任务。"""
        # 无截止日期强制为 idea
        status = task_create.status
        if not task_create.due_date and status != "idea":
            status = "idea"

        task = Task(
            title=task_create.title,
            description=task_create.description,
            assignee=task_create.assignee,
            due_date=task_create.due_date,
            priority=task_create.priority,
            status=status,
            source=task_create.source,
            source_detail=task_create.source_detail,
        )
        db.add(task)
        await db.flush()
        await db.refresh(task)
        return task

    @staticmethod
    async def update_task(db: AsyncSession, task_id: int, task_update: TaskUpdate) -> Optional[Task]:
        """更新任务。"""
        task = await TaskService.get_task(db, task_id)
        if task is None:
            return None

        update_data = task_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(task, key, value)

        # 无截止日期强制为 idea
        if not task.due_date and task.status != "idea":
            task.status = "idea"

        await db.flush()
        await db.refresh(task)
        return task

    @staticmethod
    async def patch_status(db: AsyncSession, task_id: int, new_status: str) -> Optional[Task]:
        """更新任务状态（含流转校验）。"""
        task = await TaskService.get_task(db, task_id)
        if task is None:
            return None

        current_status = task.status

        # 允许设置相同状态
        if current_status == new_status:
            return task

        # 校验流转合法性
        allowed = VALID_TRANSITIONS.get(current_status, [])
        if new_status not in allowed:
            return None

        # idea → todo 需要 due_date
        if new_status == "todo" and not task.due_date:
            return None

        task.status = new_status

        # 完成时间
        if new_status == "done":
            task.completed_at = datetime.now(timezone.utc)

        await db.flush()
        await db.refresh(task)
        return task

    @staticmethod
    async def delete_task(db: AsyncSession, task_id: int) -> bool:
        """删除任务。"""
        task = await TaskService.get_task(db, task_id)
        if task is None:
            return False
        await db.delete(task)
        await db.flush()
        return True

    @staticmethod
    async def reorder_tasks(db: AsyncSession, items: list[dict]) -> int:
        """批量更新任务排序。返回更新的条数。"""
        updated = 0
        for item in items:
            task = await TaskService.get_task(db, item["id"])
            if task is not None:
                task.sort_order = item["sort_order"]
                updated += 1
        await db.flush()
        return updated

    @staticmethod
    async def idea_to_task(
        db: AsyncSession, task_id: int, due_date: str, priority: str = "medium"
    ) -> Optional[Task]:
        """将想法转为正式任务（idea → todo）。"""
        task = await TaskService.get_task(db, task_id)
        if task is None or task.status != "idea":
            return None

        task.due_date = due_date
        task.priority = priority
        task.status = "todo"
        await db.flush()
        await db.refresh(task)
        return task
