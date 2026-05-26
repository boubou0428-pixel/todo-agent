"""解析 API 测试（确认入库逻辑）。"""

import pytest
from httpx import AsyncClient


class TestParseConfirm:
    """确认入库测试。"""

    @pytest.mark.asyncio
    async def test_confirm_tasks_with_due_date_becomes_todo(self, client: AsyncClient):
        """确认入库：有截止日期的任务变为 todo。"""
        resp = await client.post("/api/parse/confirm", json={
            "tasks": [
                {
                    "title": "有截止日期任务",
                    "due_date": "2025-12-31",
                    "priority": "high",
                }
            ],
            "source": "meeting",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert len(body["data"]) == 1
        assert body["data"][0]["status"] == "todo"
        assert body["data"][0]["source"] == "meeting"

    @pytest.mark.asyncio
    async def test_confirm_tasks_without_due_date_becomes_idea(self, client: AsyncClient):
        """确认入库：无截止日期的任务变为 idea。"""
        resp = await client.post("/api/parse/confirm", json={
            "tasks": [
                {
                    "title": "无截止日期任务",
                    "priority": "medium",
                }
            ],
            "source": "quick_note",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"][0]["status"] == "idea"

    @pytest.mark.asyncio
    async def test_confirm_multiple_tasks(self, client: AsyncClient):
        """确认入库：多个任务同时入库。"""
        resp = await client.post("/api/parse/confirm", json={
            "tasks": [
                {"title": "任务A", "due_date": "2025-12-31"},
                {"title": "任务B"},
                {"title": "任务C", "due_date": "2025-06-30", "priority": "high"},
            ],
            "source": "meeting",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert len(body["data"]) == 3
        assert body["data"][0]["status"] == "todo"
        assert body["data"][1]["status"] == "idea"
        assert body["data"][2]["status"] == "todo"

    @pytest.mark.asyncio
    async def test_confirm_empty_tasks_rejected(self, client: AsyncClient):
        """确认入库：空任务列表应被拒绝。"""
        resp = await client.post("/api/parse/confirm", json={
            "tasks": [],
            "source": "meeting",
        })
        assert resp.status_code == 422  # min_length=1

    @pytest.mark.asyncio
    async def test_confirm_task_with_assignee(self, client: AsyncClient):
        """确认入库：带有负责人。"""
        resp = await client.post("/api/parse/confirm", json={
            "tasks": [
                {
                    "title": "带负责人任务",
                    "assignee": "张三",
                    "due_date": "2025-12-31",
                }
            ],
            "source": "meeting",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"][0]["assignee"] == "张三"


class TestParseMeeting:
    """会议纪要解析（需要 LLM，测试错误路径）。"""

    @pytest.mark.asyncio
    async def test_parse_meeting_empty_content_rejected(self, client: AsyncClient):
        """空内容应被拒绝。"""
        resp = await client.post("/api/parse/meeting", json={"content": ""})
        assert resp.status_code == 422


class TestQuickNote:
    """快速录入解析（需要 LLM，测试错误路径）。"""

    @pytest.mark.asyncio
    async def test_quick_note_empty_content_rejected(self, client: AsyncClient):
        """空内容应被拒绝。"""
        resp = await client.post("/api/parse/quick-note", json={"content": ""})
        assert resp.status_code == 422
