"""ASR（语音转文字）服务层。

支持两种 ASR 后端：
1. 阿里云语音识别（Paraformer）— 默认推荐
2. OpenAI Whisper API — 备选

使用方式：在 .env 中配置 ASR_PROVIDER=aliyun 或 whisper
"""

import json
import logging
import os
import tempfile
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# 支持的音频格式
SUPPORTED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".amr", ".flac", ".ogg", ".wma"}


def scan_audio_files(directory: str) -> list[dict]:
    """扫描本地文件夹，返回音频文件列表。

    Args:
        directory: 本地文件夹路径

    Returns:
        音频文件信息列表 [{filename, filepath, size_mb, modified}]
    """
    if not os.path.isdir(directory):
        raise ValueError(f"目录不存在: {directory}")

    results = []
    for root, _dirs, files in os.walk(directory):
        for fname in files:
            ext = os.path.splitext(fname)[1].lower()
            if ext in SUPPORTED_AUDIO_EXTENSIONS:
                fpath = os.path.join(root, fname)
                try:
                    stat = os.stat(fpath)
                    results.append({
                        "filename": fname,
                        "filepath": fpath,
                        "size_mb": round(stat.st_size / (1024 * 1024), 2),
                        "modified": stat.st_mtime,
                    })
                except OSError:
                    continue

    # 按修改时间倒序
    results.sort(key=lambda x: x["modified"], reverse=True)
    return results


class ASRService:
    """语音转文字服务。"""

    @classmethod
    async def transcribe(cls, file_path: str) -> str:
        """将音频文件转为文字。

        Args:
            file_path: 音频文件本地路径

        Returns:
            转写文本
        """
        provider = getattr(settings, "ASR_PROVIDER", "aliyun")

        if not os.path.isfile(file_path):
            raise ValueError(f"文件不存在: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        if ext not in SUPPORTED_AUDIO_EXTENSIONS:
            raise ValueError(f"不支持的音频格式: {ext}，支持: {', '.join(SUPPORTED_AUDIO_EXTENSIONS)}")

        if provider == "whisper":
            return await cls._transcribe_whisper(file_path)
        else:
            return await cls._transcribe_aliyun(file_path)

    @classmethod
    async def _transcribe_aliyun(cls, file_path: str) -> str:
        """阿里云语音识别（Paraformer 实时版）。

        使用阿里云 DashScope API 的 Paraformer 模型进行语音识别。
        API 文档: https://help.aliyun.com/document_detail/2712536.html
        """
        api_key = getattr(settings, "ASR_API_KEY", "")
        if not api_key:
            raise RuntimeError("未配置 ASR_API_KEY，请在 .env 中设置阿里云 DashScope API Key")

        import base64

        # 读取文件并转 base64
        with open(file_path, "rb") as f:
            audio_data = f.read()

        file_size_mb = len(audio_data) / (1024 * 1024)

        # Paraformer 限制：
        # 1. 请求体最大 6MB（base64 编码后）
        # 2. base64 编码会增加约 33% 体积，所以原始文件应 < 4.5MB
        # 3. 大文件需要通过 OSS 上传方式
        MAX_BASE64_SIZE_MB = 4.0  # base64 编码增加 ~33%，确保编码后不超过 6MB
        if file_size_mb < MAX_BASE64_SIZE_MB:
            audio_b64 = base64.b64encode(audio_data).decode("utf-8")
            ext = os.path.splitext(file_path)[1].lower().lstrip(".")

            # 构建请求体
            request_body = {
                "model": "paraformer-v2",
                "input": {
                    "type": "base64",
                    "data": audio_b64,
                    "format": ext if ext in ("mp3", "wav", "m4a", "aac", "amr", "flac", "ogg") else "wav",
                },
                "parameters": {
                    "channel": "mono",
                    "sample_rate": 16000,
                },
            }

            headers = {
                "Authorization": f"bearer {api_key}",
                "Content-Type": "application/json",
                "X-DashScope-Async": "enable",
            }

            async with httpx.AsyncClient(timeout=30) as client:
                # 提交异步任务
                submit_resp = await client.post(
                    "https://dashscope.aliyuncs.com/api/v1/services/audio/asr/transcription",
                    headers=headers,
                    json=request_body,
                )

                if submit_resp.status_code != 200:
                    error_detail = submit_resp.text[:500]
                    logger.error(f"阿里云 ASR 提交失败: {submit_resp.status_code} {error_detail}")
                    raise RuntimeError(f"阿里云 ASR 提交失败: {submit_resp.status_code}")

                submit_data = submit_resp.json()
                task_id = submit_data.get("output", {}).get("task_id")
                if not task_id:
                    raise RuntimeError(f"阿里云 ASR 未返回 task_id: {submit_data}")

            # 轮询任务状态
            import asyncio

            headers_query = {"Authorization": f"bearer {api_key}"}
            max_attempts = 60  # 最多等 5 分钟
            for attempt in range(max_attempts):
                await asyncio.sleep(5)

                async with httpx.AsyncClient(timeout=30) as client:
                    query_resp = await client.get(
                        f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}",
                        headers=headers_query,
                    )

                if query_resp.status_code != 200:
                    logger.warning(f"查询 ASR 状态失败: {query_resp.status_code}")
                    continue

                query_data = query_resp.json()
                task_status = query_data.get("output", {}).get("task_status", "")

                if task_status == "SUCCEEDED":
                    # 提取转写结果
                    results_url = query_data.get("output", {}).get("results", [])
                    if results_url:
                        # 获取第一个结果的 URL
                        result_url = results_url[0].get("transcription_url", "")
                        if result_url:
                            async with httpx.AsyncClient(timeout=60) as client:
                                result_resp = await client.get(result_url)
                            if result_resp.status_code == 200:
                                return cls._parse_aliyun_result(result_resp.json())

                    # 备选：从 output.text 提取
                    transcripts = query_data.get("output", {}).get("text", "")
                    if transcripts:
                        return transcripts

                    raise RuntimeError("阿里云 ASR 成功但未返回转写结果")

                elif task_status == "FAILED":
                    error_msg = query_data.get("output", {}).get("message", "未知错误")
                    raise RuntimeError(f"阿里云 ASR 处理失败: {error_msg}")

                # 其他状态（PENDING/RUNNING）继续轮询
                logger.info(f"ASR 任务 {task_id} 状态: {task_status}, 等待中...")

            raise RuntimeError("阿里云 ASR 超时（5分钟未完成）")

        else:
            # 大文件：目前阿里云 Paraformer 异步 API 需要文件可通过公网 URL 访问
            # 本地大文件建议通过「扫描本地文件夹」方式处理
            raise RuntimeError(
                f"音频文件过大（{file_size_mb:.1f}MB），超过直接上传限制（{MAX_BASE64_SIZE_MB}MB）。"
                f"请使用「扫描本地文件夹」功能，或直接输入本地文件路径进行解析。"
            )

    @classmethod
    def _parse_aliyun_result(cls, result_data: dict) -> str:
        """解析阿里云 ASR 返回的 JSON 结果。

        阿里云 Paraformer 返回格式：
        {
            "transcripts": [
                {
                    "text": "完整转写文本",
                    "sentences": [...]
                }
            ]
        }
        """
        transcripts = result_data.get("transcripts", [])
        if not transcripts:
            # 尝试其他可能的格式
            return json.dumps(result_data, ensure_ascii=False)

        texts = []
        for t in transcripts:
            text = t.get("text", "")
            if text:
                texts.append(text)

        return "\n".join(texts) if texts else json.dumps(result_data, ensure_ascii=False)

    @classmethod
    async def _transcribe_whisper(cls, file_path: str) -> str:
        """OpenAI Whisper API 语音识别。

        使用 OpenAI 兼容接口的 Whisper 模型。
        """
        api_key = getattr(settings, "ASR_API_KEY", "") or settings.LLM_API_KEY
        base_url = getattr(settings, "ASR_BASE_URL", "") or settings.LLM_BASE_URL
        model = getattr(settings, "ASR_MODEL", "whisper-1")

        if not api_key:
            raise RuntimeError("未配置 ASR_API_KEY 或 LLM_API_KEY")

        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=api_key, base_url=base_url)

        with open(file_path, "rb") as audio_file:
            response = await client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                language="zh",
                response_format="text",
            )

        return response if isinstance(response, str) else str(response)
