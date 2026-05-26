"""智能解析 API：会议纪要解析 + 快速录入 + 确认入库 + 文档上传。"""

import os
import tempfile
import logging

from fastapi import APIRouter, Depends, UploadFile, File
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.task import ParsedTaskItem, TaskResponse
from app.schemas.common import APIResponse
from app.services.llm_service import LLMService
from app.services.task_service import TaskService

logger = logging.getLogger(__name__)

# 支持的文档格式
SUPPORTED_EXTENSIONS = {".docx", ".txt", ".md"}
MAX_FILE_SIZE_MB = 10  # 文档文件大小限制


def extract_text_from_docx(file_path: str) -> str:
    """从 .docx 文件提取纯文本。"""
    from docx import Document
    doc = Document(file_path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    # 也提取表格内容
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells)
            if row_text.strip(" |"):
                paragraphs.append(row_text)
    return "\n".join(paragraphs)


def extract_text_from_file(file_path: str) -> str:
    """根据文件类型提取纯文本。"""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".docx":
        return extract_text_from_docx(file_path)
    elif ext in (".txt", ".md"):
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    else:
        raise ValueError(f"不支持的文件格式: {ext}")

router = APIRouter()


class MeetingParseRequest(BaseModel):
    """会议纪要解析请求。"""

    content: str = Field(..., min_length=1, description="会议纪要文本内容")


class QuickNoteRequest(BaseModel):
    """快速录入请求。"""

    content: str = Field(..., min_length=1, description="快速输入的文本")


class ConfirmRequest(BaseModel):
    """确认入库请求。"""

    tasks: list[ParsedTaskItem] = Field(..., min_length=1, description="确认入库的任务列表")
    source: str = Field("meeting", description="来源标识")


@router.post("/meeting", response_model=APIResponse[list[ParsedTaskItem]])
async def parse_meeting(request: MeetingParseRequest):
    """解析会议纪要，提取任务列表。"""
    try:
        result = await LLMService.parse_meeting_minutes(request.content)
        return APIResponse.success(data=result.tasks)
    except Exception as e:
        error_msg = str(e)
        if "LLM" in error_msg or "openai" in error_msg.lower():
            return APIResponse.error(code=2001, message=f"LLM 调用失败: {error_msg}")
        return APIResponse.error(code=2002, message=f"解析失败: {error_msg}")


@router.post("/quick-note", response_model=APIResponse[ParsedTaskItem])
async def parse_quick_note(request: QuickNoteRequest):
    """快速录入：解析简短自然语言为结构化任务。"""
    try:
        result = await LLMService.parse_quick_note(request.content)
        return APIResponse.success(data=result)
    except Exception as e:
        error_msg = str(e)
        if "LLM" in error_msg or "openai" in error_msg.lower():
            return APIResponse.error(code=2001, message=f"LLM 调用失败: {error_msg}")
        return APIResponse.error(code=2002, message=f"解析失败: {error_msg}")


@router.post("/confirm", response_model=APIResponse[list[TaskResponse]])
async def confirm_tasks(request: ConfirmRequest, db: AsyncSession = Depends(get_db)):
    """确认解析结果入库。"""
    created_tasks = []
    for item in request.tasks:
        # 确定 status：无截止日期则为 idea
        status = "idea"
        if item.due_date:
            status = "todo"
        task_create_data = {
            "title": item.title,
            "description": item.description,
            "assignee": item.assignee,
            "due_date": item.due_date,
            "priority": item.priority,
            "status": status,
            "source": request.source,
        }
        from app.schemas.task import TaskCreate
        task_create = TaskCreate(**task_create_data)
        task = await TaskService.create_task(db, task_create)
        created_tasks.append(TaskResponse(**task.to_dict()))
    return APIResponse.success(data=created_tasks, message=f"成功入库 {len(created_tasks)} 条任务")


@router.post("/upload-meeting", response_model=APIResponse[list[ParsedTaskItem]])
async def upload_meeting_docs(files: list[UploadFile] = File(...)):
    """上传多个会议纪要文档（.docx / .txt / .md），合并提取文本后解析任务。"""
    if not files:
        return APIResponse.error(code=1000, message="未选择文件")

    all_text_parts: list[str] = []
    processed_files: list[str] = []
    errors: list[str] = []

    for file in files:
        filename = file.filename or ""
        ext = os.path.splitext(filename)[1].lower()

        # 检查格式
        if ext not in SUPPORTED_EXTENSIONS:
            errors.append(f"{filename}: 不支持的格式({ext})")
            continue

        # 保存到临时文件并提取文本
        tmp_path = None
        try:
            content_bytes = await file.read()
            file_size_mb = len(content_bytes) / (1024 * 1024)
            if file_size_mb > MAX_FILE_SIZE_MB:
                errors.append(f"{filename}: 文件过大({file_size_mb:.1f}MB)")
                continue

            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(content_bytes)
                tmp_path = tmp.name

            text = extract_text_from_file(tmp_path)
            if text.strip():
                all_text_parts.append(f"【{filename}】\n{text}")
                processed_files.append(filename)
            else:
                errors.append(f"{filename}: 文档内容为空")
        except Exception as e:
            errors.append(f"{filename}: {e}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

    if not all_text_parts:
        return APIResponse.error(
            code=1005,
            message=f"所有文件均无法解析：{'; '.join(errors)}" if errors else "未提取到有效内容",
        )

    # 合并所有文档文本，一次性提交 LLM
    combined_text = "\n\n---\n\n".join(all_text_parts)

    try:
        result = await LLMService.parse_meeting_minutes(combined_text)
        msg = f"从 {len(processed_files)} 个文档中提取 {len(result.tasks)} 条任务"
        if errors:
            msg += f"（{len(errors)} 个文件跳过）"
        return APIResponse.success(data=result.tasks, message=msg)
    except Exception as e:
        error_msg = str(e)
        if "LLM" in error_msg or "openai" in error_msg.lower():
            return APIResponse.error(code=2001, message=f"LLM 调用失败: {error_msg}")
        return APIResponse.error(code=2002, message=f"解析失败: {error_msg}")
