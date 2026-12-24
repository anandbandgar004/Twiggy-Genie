"""Phase 5 MCP server Streamable HTTP and tool-level integration tests."""

import asyncio
import json
import socket
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn
from agent.gemini_client import AIResponse, BaseAIClient, ToolCallRequest
from agent.genie import GenieAgent
from agent.tool_executor import MCPToolExecutor
from core.repositories.mongo import ensure_indexes, get_mongo_client
from core.services.user_service import create_eval_user_and_token
from core.utils.import_dataset import import_datasets
from django.conf import settings
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp_server.server import app as mcp_asgi_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def mcp_server_url():
    client = get_mongo_client()
    db_name = f"{settings.MONGODB_DATABASE}_phase5_test"
    client.drop_database(db_name)
    db = client[db_name]
    ensure_indexes(db)
    import_datasets(Path(settings.PROJECT_ROOT) / "data", db=db)

    old_db = settings.MONGODB_DATABASE
    settings.MONGODB_DATABASE = db_name

    port = _find_free_port()
    config = uvicorn.Config(mcp_asgi_app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            r = httpx.get(f"{base_url}/health", timeout=1.0)
            if r.status_code == 200:
                break
        except Exception:
            time.sleep(0.1)

    yield f"{base_url}/mcp"

    server.should_exit = True
    thread.join(timeout=5)
    settings.MONGODB_DATABASE = old_db
    client.drop_database(db_name)


@pytest.mark.anyio
async def test_mcp_auth_rejected_for_missing_or_invalid_token(mcp_server_url):
    async with httpx.AsyncClient() as client:
        r1 = await client.post(
            mcp_server_url, json={"jsonrpc": "2.0", "method": "tools/list", "id": 1}
        )
        assert r1.status_code == 401

        r2 = await client.post(
            mcp_server_url,
            headers={"Authorization": "Bearer invalid.jwt.token"},
            json={"jsonrpc": "2.0", "method": "tools/list", "id": 1},
        )
        assert r2.status_code == 401


@pytest.mark.anyio
async def test_mcp_tool_discovery_and_end_to_end_order_flow(mcp_server_url):
    user_a = create_eval_user_and_token(
        {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1500}
    )
    user_b = create_eval_user_and_token(
        {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1500}
    )
    token_a = user_a["token"]
    token_b = user_b["token"]

    http_client_a = httpx.AsyncClient(headers={"Authorization": f"Bearer {token_a}"})
    try:
        async with streamable_http_client(mcp_server_url, http_client=http_client_a) as (
            read_stream,
            write_stream,
            _,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                # 1. Verify all 8 tools are discoverable
                tools_resp = await session.list_tools()
                tool_names = {t.name for t in tools_resp.tools}
                expected_tools = {
                    "search_restaurants",
                    "get_menu",
                    "add_to_cart",
                    "view_cart",
                    "preview_order",
                    "place_order",
                    "track_order",
                    "cancel_order",
                }
                assert expected_tools == tool_names

                # 2. Search restaurants
                s_res = await session.call_tool("search_restaurants", {"city": "Bengaluru"})
                assert not s_res.isError
                s_data = json.loads(s_res.content[0].text)
                assert s_data["count"] > 0

                # 3. Get menu for R001
                m_res = await session.call_tool("get_menu", {"restaurant_id": "R001"})
                assert not m_res.isError
                m_data = json.loads(m_res.content[0].text)
                assert m_data["restaurant_id"] == "R001"
                assert m_data["total_dishes"] > 0

                # 4. Allergen violation blocked via MCP
                db = get_mongo_client()[settings.MONGODB_DATABASE]
                open_ids = [r["restaurant_id"] for r in db["restaurants"].find({"is_open": True})]
                peanut_dish = db["dishes"].find_one(
                    {"restaurant_id": {"$in": open_ids}, "veg_type": "veg", "allergens": "peanut"}
                )
                bad_add = await session.call_tool(
                    "add_to_cart", {"dish_id": peanut_dish["dish_id"], "quantity": 1}
                )
                assert bad_add.isError

                # 5. Add valid dish D0001 and view cart
                add_res = await session.call_tool(
                    "add_to_cart", {"dish_id": "D0001", "quantity": 1}
                )
                assert not add_res.isError
                cart_res = await session.call_tool("view_cart", {})
                assert not cart_res.isError
                cart_data = json.loads(cart_res.content[0].text)
                assert cart_data["items"][0]["dish_id"] == "D0001"

                # 6. Preview and place order
                prev_res = await session.call_tool("preview_order", {})
                assert not prev_res.isError
                conf_id = json.loads(prev_res.content[0].text)["confirmation_id"]

                place_res = await session.call_tool("place_order", {"confirmation_id": conf_id})
                assert not place_res.isError
                order_data = json.loads(place_res.content[0].text)
                order_id = order_data["order_id"]
                assert order_data["status"] == "PLACED"

                # 7. Track order
                track_res = await session.call_tool("track_order", {"order_id": order_id})
                assert not track_res.isError
                assert json.loads(track_res.content[0].text)["order_id"] == order_id

                # 8. Cancel order
                cancel_res = await session.call_tool("cancel_order", {"order_id": order_id})
                assert not cancel_res.isError
                assert json.loads(cancel_res.content[0].text)["status"] == "CANCELLED"
    finally:
        await http_client_a.aclose()

    # Cross-user access rejected over MCP
    http_client_b = httpx.AsyncClient(headers={"Authorization": f"Bearer {token_b}"})
    try:
        async with streamable_http_client(mcp_server_url, http_client=http_client_b) as (
            read_stream,
            write_stream,
            _,
        ):
            async with ClientSession(read_stream, write_stream) as session_b:
                await session_b.initialize()
                stolen_track = await session_b.call_tool("track_order", {"order_id": order_id})
                assert stolen_track.isError
    finally:
        await http_client_b.aclose()


@pytest.mark.anyio
async def test_mcp_concurrent_multi_user_isolation(mcp_server_url):
    """Concurrent MCP calls from two users must never leak ContextVar auth state."""
    user_a = create_eval_user_and_token(
        {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1500}
    )
    user_b = create_eval_user_and_token(
        {"diet": "veg", "allergens": [], "city": "Mumbai", "budget": 1500}
    )

    async def run_for_user(token: str, expected_city: str):
        async with httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as hc:
            async with streamable_http_client(mcp_server_url, http_client=hc) as (r, w, _):
                async with ClientSession(r, w) as s:
                    await s.initialize()
                    res = await s.call_tool("search_restaurants", {})
                    assert not res.isError
                    data = json.loads(res.content[0].text)
                    assert data["count"] > 0
                    assert all(rest["city"] == expected_city for rest in data["restaurants"])

    await asyncio.gather(
        run_for_user(user_a["token"], "Bengaluru"),
        run_for_user(user_b["token"], "Mumbai"),
    )


def test_genie_agent_uses_mcp_tool_executor_end_to_end(mcp_server_url):
    """Verify GenieAgent + MCPToolExecutor works end-to-end against the live /mcp server."""
    user_info = create_eval_user_and_token(
        {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1500}
    )
    user = user_info["user"]
    token = user_info["token"]

    class _ScriptedAI(BaseAIClient):
        def __init__(self):
            self.step = 0

        def generate(self, *, system_prompt, messages, tools):
            self.step += 1
            if self.step == 1:
                return AIResponse(
                    text="",
                    tool_calls=[ToolCallRequest("search_restaurants", {"city": "Bengaluru"})],
                )
            if self.step == 2:
                return AIResponse(
                    text="",
                    tool_calls=[ToolCallRequest("add_to_cart", {"dish_id": "D0001", "quantity": 1})],
                )
            if self.step == 3:
                return AIResponse(text="", tool_calls=[ToolCallRequest("preview_order", {})])
            return AIResponse(text="Preview ready via MCP!")

    executor = MCPToolExecutor(bearer_token=token, mcp_url=mcp_server_url)
    genie = GenieAgent(ai_client=_ScriptedAI(), tool_executor=executor)
    res = genie.handle_message(user_id=user["id"], message="Order dosa")
    assert len(res["tool_calls"]) == 3
    assert all(tc["ok"] for tc in res["tool_calls"])
    assert res["active_preview"] is not None
    assert res["cart"]["items"][0]["dish_id"] == "D0001"

    # Verify update_cart_item with quantity=0 removes item via MCP (no direct bypass)
    rem_res = executor.execute(user["id"], "update_cart_item", {"dish_id": "D0001", "quantity": 0})
    assert rem_res["ok"] is True
    assert rem_res["data"]["items"] == []


@pytest.mark.anyio
async def test_mcp_dns_rebinding_protection_rejects_untrusted_host(mcp_server_url):
    user_info = create_eval_user_and_token(
        {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500}
    )
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            mcp_server_url,
            headers={
                "Authorization": f"Bearer {user_info['token']}",
                "Host": "evil.attacker.example",
            },
            json={"jsonrpc": "2.0", "method": "tools/list", "id": 1},
        )
        assert resp.status_code == 421
