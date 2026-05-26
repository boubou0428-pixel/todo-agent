"""成员服务层：CRUD + 姓名查询。"""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member import Member
from app.schemas.member import MemberCreate, MemberUpdate


class MemberService:
    """成员业务逻辑。"""

    @staticmethod
    async def list_members(db: AsyncSession) -> list[Member]:
        """获取所有成员。"""
        result = await db.execute(select(Member).order_by(Member.name))
        return list(result.scalars().all())

    @staticmethod
    async def get_member(db: AsyncSession, member_id: int) -> Optional[Member]:
        """获取单个成员。"""
        result = await db.execute(select(Member).where(Member.id == member_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_name(db: AsyncSession, name: str) -> Optional[Member]:
        """按姓名查询成员。"""
        result = await db.execute(select(Member).where(Member.name == name))
        return result.scalar_one_or_none()

    @staticmethod
    async def create_member(db: AsyncSession, member_create: MemberCreate) -> Member:
        """创建成员。"""
        member = Member(
            name=member_create.name,
            wecom_id=member_create.wecom_id,
        )
        db.add(member)
        await db.flush()
        await db.refresh(member)
        return member

    @staticmethod
    async def update_member(
        db: AsyncSession, member_id: int, member_update: MemberUpdate
    ) -> Optional[Member]:
        """更新成员。"""
        member = await MemberService.get_member(db, member_id)
        if member is None:
            return None

        update_data = member_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(member, key, value)

        await db.flush()
        await db.refresh(member)
        return member

    @staticmethod
    async def delete_member(db: AsyncSession, member_id: int) -> bool:
        """删除成员。"""
        member = await MemberService.get_member(db, member_id)
        if member is None:
            return False
        await db.delete(member)
        await db.flush()
        return True
