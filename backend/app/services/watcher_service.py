"""文件夹监控服务：自动扫描指定目录，发现新文件后自动解析生成待办。

核心流程：
1. 定时扫描所有已配置的监控目录
2. 对比 ScanLog 找出新增文件
3. 自动解析：音频走 ASR → LLM，文本直接走 LLM
4. 解析出的任务自动入库
"""

import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_factory
from app.models.scan_log import ScanLog
from app.models.watch_directory import WatchDirectory
from app.services.asr_service import ASRService, SUPPORTED_AUDIO_EXTENSIONS
from app.services.llm_service import LLMService
from app.services.task_service import TaskService
from app.schemas.task import TaskCreate

logger = logging.getLogger(__name__)

# 支持的文本文件格式
SUPPORTED_TEXT_EXTENSIONS = {".txt", ".md", ".doc", ".docx"}

# 所有支持的格式
SUPPORTED_EXTENSIONS = SUPPORTED_AUDIO_EXTENSIONS | SUPPORTED_TEXT_EXTENSIONS


def classify_file(filepath: str) -> Optional[str]:
    """判断文件类型。

    Returns:
        "audio" / "text" / None（不支持的格式）
    """
    ext = os.path.splitext(filepath)[1].lower()
    if ext in SUPPORTED_AUDIO_EXTENSIONS:
        return "audio"
    elif ext in SUPPORTED_TEXT_EXTENSIONS:
        return "text"
    return None


def read_text_file(filepath: str) -> str:
    """读取文本文件内容。支持多种编码。"""
    # 尝试多种编码
    for encoding in ["utf-8", "gbk", "gb2312", "utf-16"]:
        try:
            with open(filepath, "r", encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise RuntimeError(f"无法解码文件: {filepath}")


class WatcherService:
    """文件夹监控与自动解析服务。"""

    # 定时任务句柄
    _task: Optional[asyncio.Task] = None
    # 扫描间隔（秒）
    _interval: int = 300  # 默认5分钟

    @classmethod
    def get_interval(cls) -> int:
        """获取当前扫描间隔。"""
        return cls._interval

    @classmethod
    def set_interval(cls, seconds: int) -> None:
        """设置扫描间隔。"""
        if seconds < 60:
            seconds = 60  # 最短1分钟
        cls._interval = seconds
        logger.info(f"扫描间隔设置为 {seconds} 秒")

    @classmethod
    async def start_watcher(cls) -> None:
        """启动后台定时扫描任务。"""
        if cls._task is not None and not cls._task.done():
            logger.info("监控任务已在运行")
            return

        cls._task = asyncio.create_task(cls._watch_loop())
        logger.info(f"文件夹监控已启动，间隔 {cls._interval} 秒")

    @classmethod
    async def stop_watcher(cls) -> None:
        """停止后台定时扫描任务。"""
        if cls._task and not cls._task.done():
            cls._task.cancel()
            try:
                await cls._task
            except asyncio.CancelledError:
                pass
        cls._task = None
        logger.info("文件夹监控已停止")

    @classmethod
    def is_running(cls) -> bool:
        """检查监控是否在运行。"""
        return cls._task is not None and not cls._task.done()

    @classmethod
    async def _watch_loop(cls) -> None:
        """监控循环。"""
        while True:
            try:
                await asyncio.sleep(cls._interval)
                await cls.scan_all_directories()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"监控循环异常: {e}", exc_info=True)

    @classmethod
    async def scan_all_directories(cls) -> dict:
        """扫描所有已启用的监控目录。

        Returns:
            扫描结果摘要 {directories_scanned, new_files_found, files_parsed, tasks_created}
        """
        result = {
            "directories_scanned": 0,
            "new_files_found": 0,
            "files_parsed": 0,
            "tasks_created": 0,
        }

        async with async_session_factory() as db:
            # 查询所有启用的监控目录
            stmt = select(WatchDirectory).where(WatchDirectory.enabled == True)
            watch_dirs = (await db.execute(stmt)).scalars().all()

            if not watch_dirs:
                return result

            for watch_dir in watch_dirs:
                if not os.path.isdir(watch_dir.path):
                    logger.warning(f"监控目录不存在: {watch_dir.path}")
                    continue

                result["directories_scanned"] += 1

                # 扫描目录中的文件
                new_files = await cls._find_new_files(db, watch_dir)
                result["new_files_found"] += len(new_files)

                # 更新最后扫描时间
                watch_dir.last_scanned_at = datetime.now(timezone.utc)
                await db.commit()

                # 自动解析新文件
                if watch_dir.auto_parse:
                    for scan_log in new_files:
                        try:
                            tasks_count = await cls._process_file(db, scan_log)
                            result["files_parsed"] += 1
                            result["tasks_created"] += tasks_count
                        except Exception as e:
                            logger.error(f"处理文件失败 {scan_log.filepath}: {e}")
                            scan_log.status = "failed"
                            scan_log.error_message = str(e)[:500]
                            scan_log.processed_at = datetime.now(timezone.utc)
                            await db.commit()

        if result["new_files_found"] > 0:
            logger.info(
                f"扫描完成: 扫描 {result['directories_scanned']} 个目录, "
                f"发现 {result['new_files_found']} 个新文件, "
                f"解析 {result['files_parsed']} 个, "
                f"创建 {result['tasks_created']} 条任务"
            )

        return result

    @classmethod
    async def _find_new_files(cls, db: AsyncSession, watch_dir: WatchDirectory) -> list:
        """在监控目录中查找新增文件（ScanLog 中未记录的）。

        Returns:
            新增的 ScanLog 对象列表
        """
        new_scan_logs = []

        # 遍历目录
        for root, _dirs, files in os.walk(watch_dir.path):
            if not watch_dir.recursive and root != watch_dir.path:
                continue

            for fname in files:
                fpath = os.path.join(root, fname)
                file_type = classify_file(fpath)

                if file_type is None:
                    continue  # 不支持的格式，跳过

                # 检查是否已处理过
                stmt = select(ScanLog).where(ScanLog.filepath == fpath)
                existing = (await db.execute(stmt)).scalar_one_or_none()

                if existing is not None:
                    continue  # 已存在，跳过

                # 创建 ScanLog 记录
                try:
                    stat = os.stat(fpath)
                    file_size_mb = round(stat.st_size / (1024 * 1024), 2)
                except OSError:
                    file_size_mb = 0

                scan_log = ScanLog(
                    filepath=fpath,
                    filename=fname,
                    file_type=file_type,
                    directory=watch_dir.path,
                    status="pending",
                    file_size_mb=file_size_mb,
                )
                db.add(scan_log)
                new_scan_logs.append(scan_log)

        if new_scan_logs:
            await db.commit()
            # 刷新以获取 ID
            for sl in new_scan_logs:
                await db.refresh(sl)

        return new_scan_logs

    @classmethod
    async def _process_file(cls, db: AsyncSession, scan_log: ScanLog) -> int:
        """处理单个文件：读取/转写 → LLM 解析 → 入库。

        Returns:
            创建的任务数量
        """
        scan_log.status = "processing"
        await db.commit()

        try:
            # 第一步：获取文本内容
            if scan_log.file_type == "audio":
                # 录音文件：ASR 转文字
                transcript = await ASRService.transcribe(scan_log.filepath)
            else:
                # 文本文件：直接读取
                transcript = read_text_file(scan_log.filepath)

            if not transcript or not transcript.strip():
                scan_log.status = "failed"
                scan_log.error_message = "文件内容为空或无法识别"
                scan_log.processed_at = datetime.now(timezone.utc)
                await db.commit()
                return 0

            scan_log.transcript = transcript

            # 第二步：LLM 解析提取任务
            result = await LLMService.parse_meeting_minutes(transcript)

            # 第三步：自动入库
            created_count = 0
            source = "audio_scan" if scan_log.file_type == "audio" else "text_scan"

            for item in result.tasks:
                status = "todo" if item.due_date else "idea"
                task_create = TaskCreate(
                    title=item.title,
                    description=item.description,
                    assignee=item.assignee,
                    due_date=item.due_date,
                    priority=item.priority or "medium",
                    status=status,
                    source=source,
                    source_detail=f"自动扫描: {scan_log.filename}",
                )
                await TaskService.create_task(db, task_create)
                created_count += 1

            scan_log.status = "parsed"
            scan_log.tasks_count = created_count
            scan_log.processed_at = datetime.now(timezone.utc)
            await db.commit()

            logger.info(f"文件 {scan_log.filename} 处理完成，创建 {created_count} 条任务")
            return created_count

        except Exception as e:
            scan_log.status = "failed"
            scan_log.error_message = str(e)[:500]
            scan_log.processed_at = datetime.now(timezone.utc)
            await db.commit()
            raise

    @classmethod
    async def scan_single_directory(cls, directory_id: int) -> dict:
        """手动触发单个目录的扫描。"""
        async with async_session_factory() as db:
            stmt = select(WatchDirectory).where(WatchDirectory.id == directory_id)
            watch_dir = (await db.execute(stmt)).scalar_one_or_none()
            if not watch_dir:
                raise ValueError(f"监控目录不存在: {directory_id}")

            new_files = await cls._find_new_files(db, watch_dir)
            watch_dir.last_scanned_at = datetime.now(timezone.utc)
            await db.commit()

            tasks_created = 0
            if watch_dir.auto_parse:
                for scan_log in new_files:
                    try:
                        tasks_created += await cls._process_file(db, scan_log)
                    except Exception as e:
                        logger.error(f"处理文件失败: {e}")

            return {
                "directory": watch_dir.path,
                "new_files_found": len(new_files),
                "tasks_created": tasks_created,
            }
