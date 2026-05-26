"""成员 CRUD 测试。"""

import pytest
from httpx import AsyncClient


class TestMemberCreate:
    """创建成员测试。"""

    @pytest.mark.asyncio
    async def test_create_member_basic(self, client: AsyncClient):
        """基本创建成员。"""
        resp = await client.post("/api/members", json={
            "name": "测试成员",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["name"] == "测试成员"

    @pytest.mark.asyncio
    async def test_create_member_with_wecom_id(self, client: AsyncClient):
        """创建带企微 ID 的成员。"""
        resp = await client.post("/api/members", json={
            "name": "企微成员",
            "wecom_id": "wecom_123",
        })
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["name"] == "企微成员"
        assert body["data"]["wecom_id"] == "wecom_123"

    @pytest.mark.asyncio
    async def test_create_member_duplicate_name_rejected(self, client: AsyncClient):
        """重名成员应被拒绝（code=1001）。"""
        await client.post("/api/members", json={"name": "唯一名"})
        resp = await client.post("/api/members", json={"name": "唯一名"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1001
        assert "已存在" in body["message"]

    @pytest.mark.asyncio
    async def test_create_member_empty_name_rejected(self, client: AsyncClient):
        """空姓名应被拒绝（422 参数校验）。"""
        resp = await client.post("/api/members", json={"name": ""})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_create_member_name_too_long_rejected(self, client: AsyncClient):
        """姓名超过 100 字符应被拒绝。"""
        resp = await client.post("/api/members", json={"name": "A" * 101})
        assert resp.status_code == 422


class TestMemberRead:
    """读取成员测试。"""

    @pytest.mark.asyncio
    async def test_list_members(self, client: AsyncClient):
        """成员列表。"""
        resp = await client.get("/api/members")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert isinstance(body["data"], list)

    @pytest.mark.asyncio
    async def test_get_member_by_id(self, client: AsyncClient):
        """按 ID 获取成员。"""
        create_resp = await client.post("/api/members", json={"name": "查询成员"})
        member_id = create_resp.json()["data"]["id"]
        resp = await client.get(f"/api/members/{member_id}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["name"] == "查询成员"

    @pytest.mark.asyncio
    async def test_get_member_not_found(self, client: AsyncClient):
        """获取不存在的成员返回 1002。"""
        resp = await client.get("/api/members/99999")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002


class TestMemberUpdate:
    """更新成员测试。"""

    @pytest.mark.asyncio
    async def test_update_member_name(self, client: AsyncClient):
        """更新成员姓名。"""
        create_resp = await client.post("/api/members", json={"name": "原名"})
        member_id = create_resp.json()["data"]["id"]
        resp = await client.put(f"/api/members/{member_id}", json={"name": "新名"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["name"] == "新名"

    @pytest.mark.asyncio
    async def test_update_member_wecom_id(self, client: AsyncClient):
        """更新成员企微 ID。"""
        create_resp = await client.post("/api/members", json={"name": "更新企微"})
        member_id = create_resp.json()["data"]["id"]
        resp = await client.put(f"/api/members/{member_id}", json={"wecom_id": "new_wecom"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["wecom_id"] == "new_wecom"

    @pytest.mark.asyncio
    async def test_update_member_not_found(self, client: AsyncClient):
        """更新不存在的成员返回 1002。"""
        resp = await client.put("/api/members/99999", json={"name": "不存在"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002


class TestMemberDelete:
    """删除成员测试。"""

    @pytest.mark.asyncio
    async def test_delete_member(self, client: AsyncClient):
        """正常删除成员。"""
        create_resp = await client.post("/api/members", json={"name": "待删除成员"})
        member_id = create_resp.json()["data"]["id"]
        resp = await client.delete(f"/api/members/{member_id}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 0
        assert "删除成功" in body["message"]

    @pytest.mark.asyncio
    async def test_delete_member_not_found(self, client: AsyncClient):
        """删除不存在的成员返回 1002。"""
        resp = await client.delete("/api/members/99999")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002

    @pytest.mark.asyncio
    async def test_delete_member_then_get_not_found(self, client: AsyncClient):
        """删除后再查询应返回不存在。"""
        create_resp = await client.post("/api/members", json={"name": "删除后查询"})
        member_id = create_resp.json()["data"]["id"]
        await client.delete(f"/api/members/{member_id}")
        resp = await client.get(f"/api/members/{member_id}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1002
