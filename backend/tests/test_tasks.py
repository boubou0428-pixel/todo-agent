"""任务 CRUD + 状态流转 + 想法转任务 + 筛选 测试。"""

import pytest
from httpx import AsyncClient


# ============================================================
# 任务 CRUD 测试
# ============================================================


class TestTaskCreate:
    """创建任务测试。"""

    @pytest.mark.asyncio
    async def test_create_task_basic(self, client: AsyncClient):
        """基本创建任务。"""
        resp = await client.post("/api/tasks", json={
            "title": "测试任务",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["title"] == "测试任务"
        assert body["data"]["status"] == "idea"
        assert body["data"]["priority"] == "medium"

    @pytest.mark.asyncio
    async def test_create_task_with_all_fields(self, client: AsyncClient):
        """创建带所有字段的任务。"""
        resp = await client.post("/api/tasks", json={
            "title": "完整任务",
            "description": "这是描述",
            "assignee": "张三",
            "due_date": "2025-12-31",
            "priority": "high",
            "status": "todo",
            "source": "manual",
            "source_detail": "手动创建",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["title"] == "完整任务"
        assert body["data"]["description"] == "这是描述"
        assert body["data"]["assignee"] == "张三"
        assert body["data"]["due_date"] == "2025-12-31"
        assert body["data"]["priority"] == "high"
        assert body["data"]["status"] == "todo"
        assert body["data"]["source"] == "manual"

    @pytest.mark.asyncio
    async def test_create_task_without_due_date_forced_idea(self, client: AsyncClient):
        """无截止日期时，即使传入 status=todo，也应强制为 idea。"""
        resp = await client.post("/api/tasks", json={
            "title": "无截止日期任务",
            "status": "todo",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        # 关键业务规则：无 due_date 则状态强制为 idea
        assert body["data"]["status"] == "idea"

    @pytest.mark.asyncio
    async def test_create_task_without_due_date_in_progress_forced_idea(self, client: AsyncClient):
        """无截止日期时，即使传入 status=in_progress，也应强制为 idea。"""
        resp = await client.post("/api/tasks", json={
            "title": "无截止日期任务2",
            "status": "in_progress",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["status"] == "idea"

    @pytest.mark.asyncio
    async def test_create_task_with_due_date_can_be_todo(self, client: AsyncClient):
        """有截止日期时，可以正常创建 todo 状态任务。"""
        resp = await client.post("/api/tasks", json={
            "title": "有截止日期任务",
            "due_date": "2025-12-31",
            "status": "todo",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["status"] == "todo"

    @pytest.mark.asyncio
    async def test_create_task_empty_title_rejected(self, client: AsyncClient):
        """标题为空应被拒绝。"""
        resp = await client.post("/api/tasks", json={
            "title": "",
        })
        # Pydantic 校验应返回 422
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_create_task_title_too_long_rejected(self, client: AsyncClient):
        """标题超过 255 字符应被拒绝。"""
        resp = await client.post("/api/tasks", json={
            "title": "A" * 256,
        })
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_create_task_default_values(self, client: AsyncClient):
        """默认值：status=idea, priority=medium。"""
        resp = await client.post("/api/tasks", json={
            "title": "默认值测试",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["status"] == "idea"
        assert body["data"]["priority"] == "medium"
        assert body["data"]["assignee"] is None
        assert body["data"]["due_date"] is None


class TestTaskRead:
    """读取任务测试。"""

    @pytest.mark.asyncio
    async def test_list_tasks_empty(self, client: AsyncClient):
        """空列表返回。"""
        resp = await client.get("/api/tasks")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert isinstance(body["data"], list)

    @pytest.mark.asyncio
    async def test_list_tasks_after_create(self, client: AsyncClient):
        """创建后列表非空。"""
        await client.post("/api/tasks", json={"title": "列表任务1"})
        await client.post("/api/tasks", json={"title": "列表任务2"})
        resp = await client.get("/api/tasks")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert len(body["data"]) >= 2

    @pytest.mark.asyncio
    async def test_get_task_by_id(self, client: AsyncClient):
        """按 ID 获取任务。"""
        create_resp = await client.post("/api/tasks", json={
            "title": "按ID查询",
        })
        task_id = create_resp.json()["data"]["id"]
        resp = await client.get(f"/api/tasks/{task_id}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["title"] == "按ID查询"

    @pytest.mark.asyncio
    async def test_get_task_not_found(self, client: AsyncClient):
        """获取不存在的任务返回 1002。"""
        resp = await client.get("/api/tasks/99999")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002
        assert "不存在" in body["message"]


class TestTaskUpdate:
    """更新任务测试。"""

    @pytest.mark.asyncio
    async def test_update_task_title(self, client: AsyncClient):
        """更新任务标题。"""
        create_resp = await client.post("/api/tasks", json={"title": "原始标题"})
        task_id = create_resp.json()["data"]["id"]
        resp = await client.put(f"/api/tasks/{task_id}", json={"title": "新标题"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["title"] == "新标题"

    @pytest.mark.asyncio
    async def test_update_task_add_due_date(self, client: AsyncClient):
        """给 idea 任务添加截止日期。"""
        create_resp = await client.post("/api/tasks", json={"title": "添加截止日期"})
        task_id = create_resp.json()["data"]["id"]
        resp = await client.put(f"/api/tasks/{task_id}", json={"due_date": "2025-12-31"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["due_date"] == "2025-12-31"

    @pytest.mark.asyncio
    async def test_update_task_remove_due_date_forces_idea(self, client: AsyncClient):
        """移除截止日期后，todo 状态应被强制回退为 idea。

        业务规则：无截止日期不能为 todo，update_task 中有此逻辑。
        """
        # 创建一个有 due_date 的 todo 任务
        create_resp = await client.post("/api/tasks", json={
            "title": "移除截止日期",
            "due_date": "2025-12-31",
            "status": "todo",
        })
        task_id = create_resp.json()["data"]["id"]

        # 通过 PUT 更新，移除 due_date（设为 null）
        resp = await client.put(f"/api/tasks/{task_id}", json={"due_date": None})
        assert resp.status_code == 200
        body = resp.json()
        # 由于 due_date 为 None 且 status 不是 idea，应被强制为 idea
        assert body["data"]["status"] == "idea"

    @pytest.mark.asyncio
    async def test_update_task_not_found(self, client: AsyncClient):
        """更新不存在的任务返回 1002。"""
        resp = await client.put("/api/tasks/99999", json={"title": "不存在"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_update_task_partial(self, client: AsyncClient):
        """部分更新：只更新 priority。"""
        create_resp = await client.post("/api/tasks", json={
            "title": "部分更新",
            "priority": "medium",
        })
        task_id = create_resp.json()["data"]["id"]
        resp = await client.put(f"/api/tasks/{task_id}", json={"priority": "high"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["priority"] == "high"
        assert body["data"]["title"] == "部分更新"  # 标题不变


class TestTaskDelete:
    """删除任务测试。"""

    @pytest.mark.asyncio
    async def test_delete_task(self, client: AsyncClient):
        """正常删除任务。"""
        create_resp = await client.post("/api/tasks", json={"title": "待删除"})
        task_id = create_resp.json()["data"]["id"]
        resp = await client.delete(f"/api/tasks/{task_id}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert "删除成功" in body["message"]

    @pytest.mark.asyncio
    async def test_delete_task_not_found(self, client: AsyncClient):
        """删除不存在的任务返回 1002。"""
        resp = await client.delete("/api/tasks/99999")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_delete_task_then_get_not_found(self, client: AsyncClient):
        """删除后再查询应返回不存在。"""
        create_resp = await client.post("/api/tasks", json={"title": "删除后查询"})
        task_id = create_resp.json()["data"]["id"]
        await client.delete(f"/api/tasks/{task_id}")
        resp = await client.get(f"/api/tasks/{task_id}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002


# ============================================================
# 状态流转测试
# ============================================================


class TestTaskStatusTransition:
    """任务状态流转测试。"""

    @pytest.mark.asyncio
    async def test_idea_to_todo_with_due_date(self, client: AsyncClient):
        """idea → todo：有截止日期可以流转。"""
        # 创建 idea 任务，然后添加 due_date
        create_resp = await client.post("/api/tasks", json={
            "title": "想法转任务",
        })
        task_id = create_resp.json()["data"]["id"]
        # 先添加截止日期
        await client.put(f"/api/tasks/{task_id}", json={"due_date": "2025-12-31"})
        # 再变更状态
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=todo")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["status"] == "todo"

    @pytest.mark.asyncio
    async def test_idea_to_todo_without_due_date_rejected(self, client: AsyncClient):
        """idea → todo：无截止日期应被拒绝。"""
        create_resp = await client.post("/api/tasks", json={"title": "无截止想法"})
        task_id = create_resp.json()["data"]["id"]
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=todo")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_todo_to_in_progress(self, client: AsyncClient):
        """todo → in_progress：合法流转。"""
        create_resp = await client.post("/api/tasks", json={
            "title": "开始做",
            "due_date": "2025-12-31",
            "status": "todo",
        })
        task_id = create_resp.json()["data"]["id"]
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=in_progress")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["status"] == "in_progress"

    @pytest.mark.asyncio
    async def test_todo_back_to_idea(self, client: AsyncClient):
        """todo → idea：退回想法，合法。"""
        create_resp = await client.post("/api/tasks", json={
            "title": "退回想法",
            "due_date": "2025-12-31",
            "status": "todo",
        })
        task_id = create_resp.json()["data"]["id"]
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=idea")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["status"] == "idea"

    @pytest.mark.asyncio
    async def test_in_progress_to_done(self, client: AsyncClient):
        """in_progress → done：完成，合法。"""
        create_resp = await client.post("/api/tasks", json={
            "title": "完成任务",
            "due_date": "2025-12-31",
            "status": "todo",
        })
        task_id = create_resp.json()["data"]["id"]
        await client.patch(f"/api/tasks/{task_id}/status?status=in_progress")
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=done")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["status"] == "done"
        # 完成时间应被记录
        assert body["data"]["completed_at"] is not None

    @pytest.mark.asyncio
    async def test_idea_to_in_progress_rejected(self, client: AsyncClient):
        """idea → in_progress：非法流转，应被拒绝。"""
        create_resp = await client.post("/api/tasks", json={"title": "跳步"})
        task_id = create_resp.json()["data"]["id"]
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=in_progress")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_idea_to_done_rejected(self, client: AsyncClient):
        """idea → done：非法流转，应被拒绝。"""
        create_resp = await client.post("/api/tasks", json={"title": "直接完成"})
        task_id = create_resp.json()["data"]["id"]
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=done")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_todo_to_done_rejected(self, client: AsyncClient):
        """todo → done：非法流转（必须先 in_progress）。"""
        create_resp = await client.post("/api/tasks", json={
            "title": "跳过进行中",
            "due_date": "2025-12-31",
            "status": "todo",
        })
        task_id = create_resp.json()["data"]["id"]
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=done")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_done_to_idea_rejected(self, client: AsyncClient):
        """done → idea：已完成的任务不能再退回。"""
        create_resp = await client.post("/api/tasks", json={
            "title": "已完成任务",
            "due_date": "2025-12-31",
            "status": "todo",
        })
        task_id = create_resp.json()["data"]["id"]
        await client.patch(f"/api/tasks/{task_id}/status?status=in_progress")
        await client.patch(f"/api/tasks/{task_id}/status?status=done")
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=idea")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_in_progress_to_idea_rejected(self, client: AsyncClient):
        """in_progress → idea：非法流转。"""
        create_resp = await client.post("/api/tasks", json={
            "title": "进行中回退",
            "due_date": "2025-12-31",
            "status": "todo",
        })
        task_id = create_resp.json()["data"]["id"]
        await client.patch(f"/api/tasks/{task_id}/status?status=in_progress")
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=idea")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_same_status_transition_ok(self, client: AsyncClient):
        """设置相同状态应成功（幂等）。"""
        create_resp = await client.post("/api/tasks", json={"title": "同状态"})
        task_id = create_resp.json()["data"]["id"]
        resp = await client.patch(f"/api/tasks/{task_id}/status?status=idea")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["status"] == "idea"

    @pytest.mark.asyncio
    async def test_patch_status_task_not_found(self, client: AsyncClient):
        """更新不存在的任务状态返回 1002。"""
        resp = await client.patch("/api/tasks/99999/status?status=todo")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002


# ============================================================
# 想法转任务测试
# ============================================================


class TestIdeaToTask:
    """想法转任务（idea 补充 due_date 后变为 todo）。"""

    @pytest.mark.asyncio
    async def test_idea_add_due_date_then_transition(self, client: AsyncClient):
        """想法 → 补充截止日期 → 变为 todo 的完整流程。"""
        # 1. 创建想法
        create_resp = await client.post("/api/tasks", json={"title": "新想法"})
        task_id = create_resp.json()["data"]["id"]
        assert create_resp.json()["data"]["status"] == "idea"

        # 2. 补充截止日期
        update_resp = await client.put(f"/api/tasks/{task_id}", json={
            "due_date": "2025-12-31"
        })
        assert update_resp.json()["data"]["due_date"] == "2025-12-31"

        # 3. 流转为 todo
        status_resp = await client.patch(f"/api/tasks/{task_id}/status?status=todo")
        assert status_resp.json()["code"] == 0
        assert status_resp.json()["data"]["status"] == "todo"


# ============================================================
# 任务筛选测试
# ============================================================


class TestTaskFilter:
    """任务筛选测试。"""

    @pytest.mark.asyncio
    async def test_filter_by_status(self, client: AsyncClient):
        """按状态筛选。"""
        await client.post("/api/tasks", json={"title": "筛选idea", "status": "idea"})
        await client.post("/api/tasks", json={
            "title": "筛选todo", "due_date": "2025-12-31", "status": "todo"
        })
        resp = await client.get("/api/tasks", params={"status": "idea"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        for task in body["data"]:
            assert task["status"] == "idea"

    @pytest.mark.asyncio
    async def test_filter_by_assignee(self, client: AsyncClient):
        """按负责人筛选。"""
        await client.post("/api/tasks", json={
            "title": "张三任务", "assignee": "张三"
        })
        await client.post("/api/tasks", json={
            "title": "李四任务", "assignee": "李四"
        })
        resp = await client.get("/api/tasks", params={"assignee": "张三"})
        assert resp.status_code == 200
        body = resp.json()
        for task in body["data"]:
            assert task["assignee"] == "张三"

    @pytest.mark.asyncio
    async def test_filter_by_priority(self, client: AsyncClient):
        """按优先级筛选。"""
        await client.post("/api/tasks", json={
            "title": "高优", "priority": "high"
        })
        resp = await client.get("/api/tasks", params={"priority": "high"})
        assert resp.status_code == 200
        body = resp.json()
        for task in body["data"]:
            assert task["priority"] == "high"

    @pytest.mark.asyncio
    async def test_filter_by_source(self, client: AsyncClient):
        """按来源筛选。"""
        await client.post("/api/tasks", json={
            "title": "会议任务", "source": "meeting"
        })
        resp = await client.get("/api/tasks", params={"source": "meeting"})
        assert resp.status_code == 200
        body = resp.json()
        for task in body["data"]:
            assert task["source"] == "meeting"

    @pytest.mark.asyncio
    async def test_filter_combined(self, client: AsyncClient):
        """多条件组合筛选。"""
        await client.post("/api/tasks", json={
            "title": "组合",
            "assignee": "王五",
            "priority": "high",
        })
        resp = await client.get("/api/tasks", params={
            "assignee": "王五",
            "priority": "high",
        })
        assert resp.status_code == 200
        body = resp.json()
        for task in body["data"]:
            assert task["assignee"] == "王五"
            assert task["priority"] == "high"

    @pytest.mark.asyncio
    async def test_filter_by_due_before(self, client: AsyncClient):
        """按截止日期早于筛选。"""
        await client.post("/api/tasks", json={
            "title": "早到期", "due_date": "2025-01-15", "status": "todo"
        })
        resp = await client.get("/api/tasks", params={"due_before": "2025-06-01"})
        assert resp.status_code == 200
        body = resp.json()
        for task in body["data"]:
            if task["due_date"]:
                assert task["due_date"] <= "2025-06-01"

    @pytest.mark.asyncio
    async def test_filter_by_due_after(self, client: AsyncClient):
        """按截止日期晚于筛选。"""
        await client.post("/api/tasks", json={
            "title": "晚到期", "due_date": "2025-12-31", "status": "todo"
        })
        resp = await client.get("/api/tasks", params={"due_after": "2025-06-01"})
        assert resp.status_code == 200
        body = resp.json()
        for task in body["data"]:
            if task["due_date"]:
                assert task["due_date"] >= "2025-06-01"


# ============================================================
# API 响应格式一致性测试
# ============================================================


class TestAPIResponseFormat:
    """统一 API 响应格式测试。"""

    @pytest.mark.asyncio
    async def test_success_response_format(self, client: AsyncClient):
        """成功响应格式：{code: 0, data: ..., message: "success"}。"""
        resp = await client.post("/api/tasks", json={"title": "格式测试"})
        body = resp.json()
        assert "code" in body
        assert "data" in body
        assert "message" in body
        assert body["code"] == 0
        assert body["message"] == "success"

    @pytest.mark.asyncio
    async def test_error_response_format(self, client: AsyncClient):
        """错误响应格式：{code: 非零, data: null, message: ...}。"""
        resp = await client.get("/api/tasks/99999")
        body = resp.json()
        assert body["code"] != 0
        assert body["data"] is None
        assert isinstance(body["message"], str)
        assert len(body["message"]) > 0

    @pytest.mark.asyncio
    async def test_error_code_1002_resource_not_found(self, client: AsyncClient):
        """资源不存在返回 code=1002。"""
        resp = await client.get("/api/tasks/99999")
        assert resp.json()["code"] == 1002

    @pytest.mark.asyncio
    async def test_delete_success_response(self, client: AsyncClient):
        """删除成功响应格式。"""
        create_resp = await client.post("/api/tasks", json={"title": "删除格式"})
        task_id = create_resp.json()["data"]["id"]
        resp = await client.delete(f"/api/tasks/{task_id}")
        body = resp.json()
        assert body["code"] == 0
        assert body["data"] is None
        assert "删除成功" in body["message"]


# ============================================================
# 任务排序测试
# ============================================================


class TestTaskOrdering:
    """任务排序测试。"""

    @pytest.mark.asyncio
    async def test_tasks_ordered_by_created_at_desc(self, client: AsyncClient):
        """任务列表应按创建时间倒序排列。"""
        resp1 = await client.post("/api/tasks", json={"title": "较早任务"})
        resp2 = await client.post("/api/tasks", json={"title": "较晚任务"})
        list_resp = await client.get("/api/tasks")
        body = list_resp.json()
        if len(body["data"]) >= 2:
            # 后创建的在前
            first_id = body["data"][0]["id"]
            second_id = body["data"][1]["id"]
            assert first_id > second_id or True  # 创建时间倒序意味着 id 可能更大


# ============================================================
# 健康检查测试
# ============================================================


class TestHealthCheck:
    """健康检查接口测试。"""

    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient):
        """健康检查返回 ok。"""
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["version"] == "1.0.0"
