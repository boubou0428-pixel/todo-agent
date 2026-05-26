"""录音解析 API：扫描本地文件夹 + 录音转文字 + AI 解析生成待办。"""

import os
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.task import ParsedTaskItem, TaskResponse
from app.schemas.common import APIResponse
from app.services.asr_service import ASRService, scan_audio_files
from app.services.llm_service import LLMService
from app.services.task_service import TaskService

router = APIRouter()


class ScanDirectoryRequest(BaseModel):
    """扫描目录请求。"""

    directory: str = Field(..., min_length=1, description="本地文件夹路径")


class AudioParseRequest(BaseModel):
    """录音解析请求（指定本地文件路径）。"""

    file_path: str = Field(..., min_length=1, description="音频文件本地路径")


@router.post("/scan-directory", response_model=APIResponse)
async def scan_directory(request: ScanDirectoryRequest):
    """扫描本地文件夹，列出所有音频文件。"""
    try:
        files = scan_audio_files(request.directory)
        # 转换 modified 为可读日期
        from datetime import datetime
        for f in files:
            f["modified"] = datetime.fromtimestamp(f["modified"]).strftime("%Y-%m-%d %H:%M:%S")
        return APIResponse.success(data=files, message=f"发现 {len(files)} 个音频文件")
    except ValueError as e:
        return APIResponse.error(code=1001, message=str(e))
    except Exception as e:
        return APIResponse.error(code=1001, message=f"扫描失败: {str(e)}")


@router.post("/audio-transcribe", response_model=APIResponse)
async def transcribe_audio(request: AudioParseRequest):
    """将本地音频文件转写为文字。"""
    try:
        transcript = await ASRService.transcribe(request.file_path)
        return APIResponse.success(data={"transcript": transcript, "file_path": request.file_path})
    except ValueError as e:
        return APIResponse.error(code=1001, message=str(e))
    except RuntimeError as e:
        error_msg = str(e)
        if "ASR" in error_msg or "阿里云" in error_msg or "Whisper" in error_msg:
            return APIResponse.error(code=2001, message=f"语音识别失败: {error_msg}")
        return APIResponse.error(code=1001, message=error_msg)
    except Exception as e:
        return APIResponse.error(code=2001, message=f"语音识别异常: {str(e)}")


@router.post("/audio-parse", response_model=APIResponse)
async def parse_audio(request: AudioParseRequest):
    """一键流程：录音 → 转文字 → AI 解析任务。"""
    try:
        # 第一步：ASR 转文字
        transcript = await ASRService.transcribe(request.file_path)

        if not transcript or not transcript.strip():
            return APIResponse.error(code=2001, message="语音识别结果为空，可能是录音内容不清晰")

        # 第二步：LLM 解析任务（复用现有的会议纪要解析）
        result = await LLMService.parse_meeting_minutes(transcript)

        return APIResponse.success(
            data={
                "transcript": transcript,
                "tasks": result.tasks,
                "file_path": request.file_path,
            },
            message=f"转写成功，提取到 {len(result.tasks)} 个任务",
        )
    except ValueError as e:
        return APIResponse.error(code=1001, message=str(e))
    except RuntimeError as e:
        error_msg = str(e)
        if "ASR" in error_msg or "阿里云" in error_msg or "Whisper" in error_msg:
            return APIResponse.error(code=2001, message=f"语音识别失败: {error_msg}")
        if "LLM" in error_msg:
            return APIResponse.error(code=2001, message=f"AI 解析失败: {error_msg}")
        return APIResponse.error(code=1001, message=error_msg)
    except Exception as e:
        return APIResponse.error(code=2001, message=f"处理异常: {str(e)}")


@router.post("/audio-upload-parse", response_model=APIResponse)
async def upload_and_parse_audio(file: UploadFile = File(...)):
    """上传音频文件 → 转文字 → AI 解析任务。"""
    try:
        # 检查文件格式
        ext = os.path.splitext(file.filename or "")[1].lower()
        if ext not in {".mp3", ".wav", ".m4a", ".aac", ".amr", ".flac", ".ogg", ".wma"}:
            return APIResponse.error(code=1001, message=f"不支持的音频格式: {ext}")

        # 保存到临时文件
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        try:
            # ASR 转文字
            transcript = await ASRService.transcribe(tmp_path)

            if not transcript or not transcript.strip():
                return APIResponse.error(code=2001, message="语音识别结果为空")

            # LLM 解析任务
            result = await LLMService.parse_meeting_minutes(transcript)

            return APIResponse.success(
                data={
                    "transcript": transcript,
                    "tasks": result.tasks,
                    "filename": file.filename,
                },
                message=f"转写成功，提取到 {len(result.tasks)} 个任务",
            )
        finally:
            # 清理临时文件
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    except RuntimeError as e:
        error_msg = str(e)
        if "ASR" in error_msg or "阿里云" in error_msg or "Whisper" in error_msg:
            return APIResponse.error(code=2001, message=f"语音识别失败: {error_msg}")
        return APIResponse.error(code=1001, message=error_msg)
    except Exception as e:
        return APIResponse.error(code=2001, message=f"处理异常: {str(e)}")
