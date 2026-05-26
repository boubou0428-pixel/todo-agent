"""成员 CRUD API。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.member import MemberCreate, MemberUpdate, MemberResponse
from app.schemas.common import APIResponse
from app.services.member_service import MemberService

router = APIRouter()


@router.get("", response_model=APIResponse[list[MemberResponse]])
async def list_members(db: AsyncSession = Depends(get_db)):
    """获取所有成员列表。"""
    members = await MemberService.list_members(db)
    return APIResponse.success(data=[MemberResponse(**m.to_dict()) for m in members])


@router.get("/{member_id}", response_model=APIResponse[MemberResponse])
async def get_member(member_id: int, db: AsyncSession = Depends(get_db)):
    """获取单个成员详情。"""
    member = await MemberService.get_member(db, member_id)
    if member is None:
        return APIResponse.error(code=1002, message="成员不存在")
    return APIResponse.success(data=MemberResponse(**member.to_dict()))


@router.post("", response_model=APIResponse[MemberResponse])
async def create_member(member_create: MemberCreate, db: AsyncSession = Depends(get_db)):
    """创建成员。"""
    # 检查重名
    existing = await MemberService.get_by_name(db, member_create.name)
    if existing:
        return APIResponse.error(code=1001, message="成员姓名已存在")
    member = await MemberService.create_member(db, member_create)
    return APIResponse.success(data=MemberResponse(**member.to_dict()))


@router.put("/{member_id}", response_model=APIResponse[MemberResponse])
async def update_member(
    member_id: int, member_update: MemberUpdate, db: AsyncSession = Depends(get_db)
):
    """更新成员。"""
    member = await MemberService.update_member(db, member_id, member_update)
    if member is None:
        return APIResponse.error(code=1002, message="成员不存在")
    return APIResponse.success(data=MemberResponse(**member.to_dict()))


@router.delete("/{member_id}", response_model=APIResponse[None])
async def delete_member(member_id: int, db: AsyncSession = Depends(get_db)):
    """删除成员。"""
    success = await MemberService.delete_member(db, member_id)
    if not success:
        return APIResponse.error(code=1002, message="成员不存在")
    return APIResponse.success(message="删除成功")
