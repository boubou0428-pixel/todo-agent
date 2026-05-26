"""LLM 服务层：会议纪要解析 + 快速录入解析。"""

import json
import logging
from datetime import datetime
from typing import Optional

from openai import AsyncOpenAI

from app.config import settings
from app.schemas.task import ParsedTaskItem, ParseResult

logger = logging.getLogger(__name__)

# 会议纪要解析 Prompt
MEETING_PARSE_PROMPT = """你是一个会议纪要任务提取助手。请从以下会议纪要中提取所有可执行的任务/行动项。

【重要】今天是 {today}（星期{weekday}），请据此计算所有相对日期（如"下周三"、"本周五"、"下月底"等），并将截止日期转换为 YYYY-MM-DD 格式。

【重要】返回的 JSON 必须且只能包含以下结构，字段名不可更改：
{{"tasks": [{{"title": "任务标题", "description": "任务详细描述", "assignee": "负责人姓名", "due_date": "2024-01-15", "priority": "medium"}}]}}

字段说明：
- title: string，任务标题（必填）
- description: string 或 null，任务详细描述
- assignee: string 或 null，负责人姓名，未明确则 null
- due_date: string 或 null，截止日期 YYYY-MM-DD 格式，未提及则 null。相对日期必须转换为绝对日期
- priority: string，"high" 或 "medium" 或 "low"，默认 medium

请直接返回 JSON 对象，不要添加任何其他文字或代码块标记。

会议纪要内容：
{content}"""

# 快速录入解析 Prompt
QUICK_NOTE_PARSE_PROMPT = """你是一个任务信息提取助手。请从用户输入的简短自然语言中提取任务信息。

【重要】今天是 {today}（星期{weekday}），请据此计算所有相对日期（如"下周三"、"本周五"、"下月底"等），并将截止日期转换为 YYYY-MM-DD 格式。

【重要】返回的 JSON 必须且只能包含以下字段，字段名不可更改：
- title: string，任务标题
- description: string 或 null，任务描述
- assignee: string 或 null，负责人姓名（未提及则 null，系统会自动填充默认负责人）
- due_date: string 或 null，截止日期，格式 YYYY-MM-DD，相对日期必须转换为绝对日期
- priority: string，"high" 或 "medium" 或 "low"

请直接返回 JSON 对象，不要添加任何其他文字或代码块标记：
{{"title": "任务标题", "description": null, "assignee": "负责人", "due_date": "2024-01-15", "priority": "medium"}}

用户输入：
{content}"""


class LLMService:
    """LLM 调用服务。"""

    _client: Optional[AsyncOpenAI] = None

    @classmethod
    def _get_client(cls) -> AsyncOpenAI:
        """获取 OpenAI 异步客户端（懒初始化）。"""
        if cls._client is None:
            cls._client = AsyncOpenAI(
                api_key=settings.LLM_API_KEY,
                base_url=settings.LLM_BASE_URL,
            )
        return cls._client

    @classmethod
    async def _call_llm(cls, prompt: str) -> str:
        """调用 LLM 并返回原始文本结果。"""
        client = cls._get_client()
        try:
            response = await client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个专业的任务信息提取助手，总是返回严格的 JSON 格式。",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content
            if content is None:
                raise ValueError("LLM 返回空内容")
            return content.strip()
        except Exception as e:
            logger.error(f"LLM 调用失败: {str(e)}")
            raise RuntimeError(f"LLM 调用失败: {str(e)}") from e

    @classmethod
    def _parse_json_response(cls, raw: str) -> dict:
        """解析 LLM 返回的 JSON。"""
        # 尝试去除 markdown 代码块标记
        text = raw.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            # 去掉首行 ```json 和末行 ```
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines)

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析失败: {text[:500]}")
            raise RuntimeError(f"LLM 输出解析失败: {str(e)}") from e

    @classmethod
    def _get_today_info(cls) -> dict:
        """获取今天的日期信息，用于 Prompt 注入。"""
        now = datetime.now()
        weekday_names = ["一", "二", "三", "四", "五", "六", "日"]
        return {
            "today": now.strftime("%Y-%m-%d"),
            "weekday": weekday_names[now.weekday()],
        }

    @classmethod
    async def parse_meeting_minutes(cls, content: str) -> ParseResult:
        """解析会议纪要，提取任务列表。"""
        today_info = cls._get_today_info()
        prompt = MEETING_PARSE_PROMPT.format(
            today=today_info["today"],
            weekday=today_info["weekday"],
            content=content,
        )
        raw = await cls._call_llm(prompt)
        data = cls._parse_json_response(raw)

        tasks = []
        task_list = data.get("tasks", [])
        for item in task_list:
            tasks.append(
                ParsedTaskItem(
                    title=item.get("title", ""),
                    description=item.get("description"),
                    assignee=item.get("assignee"),
                    due_date=item.get("due_date"),
                    priority=item.get("priority", "medium"),
                )
            )

        return ParseResult(tasks=tasks)

    @classmethod
    async def parse_quick_note(cls, content: str) -> ParsedTaskItem:
        """解析快速录入的自然语言。"""
        today_info = cls._get_today_info()
        prompt = QUICK_NOTE_PARSE_PROMPT.format(
            today=today_info["today"],
            weekday=today_info["weekday"],
            content=content,
        )
        raw = await cls._call_llm(prompt)
        data = cls._parse_json_response(raw)

        return ParsedTaskItem(
            title=data.get("title", content),
            description=data.get("description"),
            assignee=data.get("assignee"),
            due_date=data.get("due_date"),
            priority=data.get("priority", "medium"),
        )
