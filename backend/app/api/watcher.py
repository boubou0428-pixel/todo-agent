"""监控管理 API：监控目录 CRUD + 扫描触发 + 扫描历史 + 监控状态。"""

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.watch_directory import WatchDirectory
from app.models.scan_log import ScanLog
from app.schemas.common import APIResponse
from app.services.watcher_service import WatcherService

router = APIRouter()


# ===== Schemas =====

class WatchDirCreate(BaseModel):
    """创建监控目录请求。"""
    path: str = Field(..., min_length=1, description="目录路径")
    recursive: bool = Field(True, description="是否递归扫描子目录")
    auto_parse: bool = Field(True, description="发现新文件后是否自动解析")


class WatchDirUpdate(BaseModel):
    """更新监控目录请求。"""
    enabled: Optional[bool] = None
    recursive: Optional[bool] = None
    auto_parse: Optional[bool] = None


class ScanTriggerRequest(BaseModel):
    """手动触发扫描请求。"""
    directory_id: Optional[int] = Field(None, description="指定目录ID，为空则扫描全部")


class WatcherConfigRequest(BaseModel):
    """监控配置请求。"""
    enabled: bool = Field(True, description="是否启用自动监控")
    interval_seconds: int = Field(300, ge=60, description="扫描间隔（秒），最短60秒")


# ===== 监控目录 CRUD =====

@router.get("/directories", response_model=APIResponse)
async def list_watch_directories(db: AsyncSession = Depends(get_db)):
    """获取所有监控目录。"""
    stmt = select(WatchDirectory).order_by(WatchDirectory.created_at)
    results = (await db.execute(stmt)).scalars().all()
    return APIResponse.success(data=[d.to_dict() for d in results])


@router.post("/directories", response_model=APIResponse)
async def create_watch_directory(request: WatchDirCreate, db: AsyncSession = Depends(get_db)):
    """添加监控目录。"""
    import os
    # 标准化路径分隔符（统一用系统默认分隔符）
    normalized_path = os.path.normpath(request.path)
    if not os.path.isdir(normalized_path):
        return APIResponse.error(code=1001, message=f"目录不存在: {request.path}")

    # 检查重复（也用标准化后的路径比较）
    stmt = select(WatchDirectory).where(WatchDirectory.path == normalized_path)
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing:
        return APIResponse.error(code=1001, message=f"该目录已在监控中")

    watch_dir = WatchDirectory(
        path=normalized_path,
        recursive=request.recursive,
        auto_parse=request.auto_parse,
    )
    db.add(watch_dir)
    await db.commit()
    await db.refresh(watch_dir)
    return APIResponse.success(data=watch_dir.to_dict(), message="监控目录添加成功")


@router.put("/directories/{directory_id}", response_model=APIResponse)
async def update_watch_directory(directory_id: int, request: WatchDirUpdate, db: AsyncSession = Depends(get_db)):
    """更新监控目录配置。"""
    stmt = select(WatchDirectory).where(WatchDirectory.id == directory_id)
    watch_dir = (await db.execute(stmt)).scalar_one_or_none()
    if not watch_dir:
        return APIResponse.error(code=1002, message="监控目录不存在")

    if request.enabled is not None:
        watch_dir.enabled = request.enabled
    if request.recursive is not None:
        watch_dir.recursive = request.recursive
    if request.auto_parse is not None:
        watch_dir.auto_parse = request.auto_parse

    await db.commit()
    await db.refresh(watch_dir)
    return APIResponse.success(data=watch_dir.to_dict(), message="更新成功")


@router.delete("/directories/{directory_id}", response_model=APIResponse)
async def delete_watch_directory(directory_id: int, db: AsyncSession = Depends(get_db)):
    """删除监控目录。"""
    stmt = select(WatchDirectory).where(WatchDirectory.id == directory_id)
    watch_dir = (await db.execute(stmt)).scalar_one_or_none()
    if not watch_dir:
        return APIResponse.error(code=1002, message="监控目录不存在")

    await db.delete(watch_dir)
    await db.commit()
    return APIResponse.success(message="监控目录已删除")


# ===== 扫描操作 =====

@router.post("/scan", response_model=APIResponse)
async def trigger_scan(request: ScanTriggerRequest = None):
    """手动触发扫描。"""
    try:
        if request and request.directory_id:
            result = await WatcherService.scan_single_directory(request.directory_id)
        else:
            result = await WatcherService.scan_all_directories()
        return APIResponse.success(data=result)
    except ValueError as e:
        return APIResponse.error(code=1002, message=str(e))
    except Exception as e:
        return APIResponse.error(code=2001, message=f"扫描失败: {str(e)}")


# ===== 扫描历史 =====

@router.get("/history", response_model=APIResponse)
async def get_scan_history(
    limit: int = 50,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """获取扫描历史记录。"""
    stmt = select(ScanLog).order_by(desc(ScanLog.created_at))

    if status:
        stmt = stmt.where(ScanLog.status == status)

    stmt = stmt.limit(min(limit, 200))
    results = (await db.execute(stmt)).scalars().all()
    return APIResponse.success(data=[r.to_dict() for r in results])


# ===== 监控状态 =====

@router.get("/status", response_model=APIResponse)
async def get_watcher_status():
    """获取监控服务状态。"""
    return APIResponse.success(data={
        "is_running": WatcherService.is_running(),
        "interval_seconds": WatcherService.get_interval(),
    })


@router.post("/config", response_model=APIResponse)
async def configure_watcher(request: WatcherConfigRequest):
    """配置监控服务。"""
    try:
        WatcherService.set_interval(request.interval_seconds)

        if request.enabled:
            await WatcherService.start_watcher()
        else:
            await WatcherService.stop_watcher()

        return APIResponse.success(
            data={
                "is_running": WatcherService.is_running(),
                "interval_seconds": WatcherService.get_interval(),
            },
            message="监控配置已更新",
        )
    except Exception as e:
        return APIResponse.error(code=1001, message=f"配置失败: {str(e)}")
