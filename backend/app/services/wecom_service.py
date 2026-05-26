"""企业微信服务层：发送消息 + 构建 Markdown 卡片 + 处理回调。"""

import json
import logging
from typing import Any, Optional

import httpx

from app.config import settings
from app.models.task import Task

logger = logging.getLogger(__name__)


class WecomService:
    """企业微信消息服务。"""

    @staticmethod
    def build_markdown_card(task: Task) -> str:
        """构建任务通知的 Markdown 内容。"""
        priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}
        status_label = {
            "idea": "💡 想法",
            "todo": "📋 待办",
            "in_progress": "🔄 进行中",
            "done": "✅ 已完成",
        }

        emoji = priority_emoji.get(task.priority, "🟡")
        status = status_label.get(task.status, task.status)

        lines = [
            f"## {emoji} {task.title}",
            f"> 状态：{status}",
        ]
        if task.assignee:
            lines.append(f"> 负责人：{task.assignee}")
        if task.due_date:
            lines.append(f"> 截止日期：{task.due_date}")
        if task.description:
            lines.append(f"\n{task.description}")

        return "\n".join(lines)

    @staticmethod
    async def send_task_notification(task: Task) -> dict:
        """通过企业微信 Webhook 发送任务通知。"""
        webhook_url = settings.WECOM_WEBHOOK_URL
        if not webhook_url:
            logger.warning("企业微信 Webhook URL 未配置，跳过发送")
            return {"status": "skipped", "reason": "webhook_url_not_configured"}

        markdown_content = WecomService.build_markdown_card(task)
        payload = {
            "msgtype": "markdown",
            "markdown": {
                "content": markdown_content,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(webhook_url, json=payload)
                result = response.json()
                if result.get("errcode", 0) != 0:
                    raise RuntimeError(f"企微发送失败: {result.get('errmsg', 'unknown')}")
                logger.info(f"企微通知发送成功: task_id={task.id}")
                return result
        except httpx.HTTPError as e:
            logger.error(f"企微 HTTP 请求失败: {str(e)}")
            raise RuntimeError(f"企微发送失败: {str(e)}") from e

    @staticmethod
    async def send_message(content: str, msg_type: str = "text") -> dict:
        """发送企业微信消息。"""
        webhook_url = settings.WECOM_WEBHOOK_URL
        if not webhook_url:
            logger.warning("企业微信 Webhook URL 未配置，跳过发送")
            return {"status": "skipped", "reason": "webhook_url_not_configured"}

        payload = {
            "msgtype": msg_type,
            msg_type: {"content": content},
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(webhook_url, json=payload)
                result = response.json()
                if result.get("errcode", 0) != 0:
                    raise RuntimeError(f"企微发送失败: {result.get('errmsg', 'unknown')}")
                return result
        except httpx.HTTPError as e:
            logger.error(f"企微 HTTP 请求失败: {str(e)}")
            raise RuntimeError(f"企微发送失败: {str(e)}") from e

    @staticmethod
    async def handle_incoming(body: bytes, headers: dict, db: Any) -> Optional[dict]:
        """处理企业微信回调消息。

        接收企微推送的消息，解析文本内容并尝试创建任务。
        """
        # 简化实现：解析企微回调 XML/JSON
        try:
            body_str = body.decode("utf-8")
        except UnicodeDecodeError:
            body_str = body.decode("gbk", errors="replace")

        # 尝试解析 JSON 格式（企微新版回调）
        try:
            data = json.loads(body_str)
            content = ""
            if "Content" in data:
                content = data["Content"]
            elif "content" in data:
                content = data["content"]
            elif "text" in data and isinstance(data["text"], dict):
                content = data["text"].get("content", "")

            if not content:
                return {"status": "ignored", "reason": "no_content"}

            # 将消息作为快速输入处理
            from app.services.llm_service import LLMService
            from app.services.task_service import TaskService
            from app.schemas.task import TaskCreate

            parsed = await LLMService.parse_quick_note(content)
            status = "idea" if not parsed.due_date else "todo"

            task_create = TaskCreate(
                title=parsed.title,
                description=parsed.description,
                assignee=parsed.assignee,
                due_date=parsed.due_date,
                priority=parsed.priority,
                status=status,
                source="wecom",
            )
            task = await TaskService.create_task(db, task_create)
            return {"status": "created", "task_id": task.id}

        except json.JSONDecodeError:
            # 非 JSON 格式，可能是验证请求
            logger.info("收到企微非 JSON 回调，可能是验证请求")
            return {"status": "ignored", "reason": "non_json_body"}
        except Exception as e:
            logger.error(f"处理企微回调失败: {str(e)}")
            raise
