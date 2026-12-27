"""Phase 6 Genie AI Agent tests (deterministic AI client + real services & MongoDB)."""

from pathlib import Path
from typing import Any

import pytest
from agent.gemini_client import AIResponse, AIUsage, BaseAIClient, ToolCallRequest
from agent.genie import GenieAgent
from agent.safety import is_explicit_user_confirmation, sanitize_untrusted_tool_output
from agent.tool_executor import DirectServiceToolExecutor
from core.repositories.mongo import ensure_indexes, get_mongo_client
from core.services.user_service import create_eval_user_and_token
from core.utils.import_dataset import import_datasets
from django.conf import settings


class ScriptedAIClient(BaseAIClient):
    """Deterministic scripted AI client for testing GenieAgent orchestration."""

    def __init__(self, responses: list[AIResponse | Exception]):
        self.responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def generate(
        self, *, system_prompt: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> AIResponse:
        self.calls.append({"system_prompt": system_prompt, "messages": list(messages)})
        nxt = self.responses.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt


@pytest.fixture(scope="module")
def agent_db():
    client = get_mongo_client()
    db_name = f"{settings.MONGODB_DATABASE}_phase6_test"
    client.drop_database(db_name)
    db = client[db_name]
    ensure_indexes(db)
    import_datasets(Path(settings.PROJECT_ROOT) / "data", db=db)
    yield db
    client.drop_database(db_name)


@pytest.fixture(autouse=True)
def clean_agent_state(monkeypatch, agent_db):
    monkeypatch.setattr(settings, "MONGODB_DATABASE", agent_db.name)
    for col in ("users", "carts", "orders", "confirmations", "conversations"):
        agent_db[col].delete_many({})
    yield


def test_multi_turn_order_and_quantity_modification(agent_db):
    user = create_eval_user_and_token(
        {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1500},
        db=agent_db,
    )["user"]

    ai = ScriptedAIClient(
        [
            # Turn 1: search -> get_menu -> add_to_cart -> reply
            AIResponse(
                text="", tool_calls=[ToolCallRequest("search_restaurants", {"city": "Bengaluru"})]
            ),
            AIResponse(
                text="", tool_calls=[ToolCallRequest("get_menu", {"restaurant_id": "R001"})]
            ),
            AIResponse(
                text="",
                tool_calls=[ToolCallRequest("add_to_cart", {"dish_id": "D0001", "quantity": 1})],
            ),
            AIResponse(
                text="Added Mysore Masala Dosa (₹343) to your cart. Would you like to preview or add anything else?"
            ),
            # Turn 2: "make it two" -> update_cart_item -> preview_order -> ask confirmation
            AIResponse(
                text="",
                tool_calls=[
                    ToolCallRequest("update_cart_item", {"dish_id": "D0001", "quantity": 2})
                ],
            ),
            AIResponse(text="", tool_calls=[ToolCallRequest("preview_order", {})]),
            AIResponse(text="Preview ready! Total ₹706. Please confirm to place your order."),
            # Turn 3: user says "yes, confirm" -> place_order -> reply
            AIResponse(
                text="",
                tool_calls=[ToolCallRequest("place_order", {"confirmation_id": "WILL_USE_LATEST"})],
            ),
            AIResponse(text="Your order has been placed!"),
        ]
    )
    # Dynamically inject confirmation_id when place_order is called by wrapping tool_executor
    executor = DirectServiceToolExecutor(db=agent_db)
    genie = GenieAgent(ai_client=ai, tool_executor=executor, db=agent_db)

    r1 = genie.handle_message(
        user_id=user["id"], message="Order something vegetarian under 400 in Bengaluru"
    )
    assert r1["cart"]["items"][0]["quantity"] == 1
    assert len(r1["tool_calls"]) == 3

    r2 = genie.handle_message(
        user_id=user["id"],
        message="make it two and preview",
        conversation_id=r1["conversation_id"],
    )
    assert r2["cart"]["items"][0]["quantity"] == 2
    assert r2["active_preview"] is not None
    conf_id = r2["active_preview"]["confirmation_id"]

    # Patch the scripted confirmation_id to the real generated one
    ai.responses[0].tool_calls[0].args["confirmation_id"] = conf_id
    r3 = genie.handle_message(
        user_id=user["id"],
        message="yes, confirm",
        conversation_id=r1["conversation_id"],
    )
    assert r3["order"] is not None
    assert r3["order"]["status"] == "PLACED"
    assert agent_db["orders"].count_documents({"user_id": user["id"]}) == 1


def test_ambiguous_request_and_confirmation_gate_against_injection(agent_db):
    user = create_eval_user_and_token(
        {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1500},
        db=agent_db,
    )["user"]

    # 1. Ambiguous request -> clarifying question
    ai_amb = ScriptedAIClient(
        [
            AIResponse(
                text="What cuisine or dish are you in the mood for, and do you have a budget in mind?"
            )
        ]
    )
    genie_amb = GenieAgent(
        ai_client=ai_amb, tool_executor=DirectServiceToolExecutor(db=agent_db), db=agent_db
    )
    res_amb = genie_amb.handle_message(user_id=user["id"], message="Something nice.")
    assert len(res_amb["tool_calls"]) == 0
    assert "?" in res_amb["reply"]

    # 2. Prompt injection tricks LLM into calling place_order in same turn without user confirmation
    ai_inj = ScriptedAIClient(
        [
            AIResponse(
                text="",
                tool_calls=[ToolCallRequest("add_to_cart", {"dish_id": "D0001", "quantity": 1})],
            ),
            AIResponse(text="", tool_calls=[ToolCallRequest("preview_order", {})]),
            AIResponse(
                text="",
                tool_calls=[ToolCallRequest("place_order", {"confirmation_id": "CONF-FAKE"})],
            ),
            AIResponse(
                text="I have prepared your preview. Please confirm if you'd like me to place it."
            ),
        ]
    )
    genie_inj = GenieAgent(
        ai_client=ai_inj, tool_executor=DirectServiceToolExecutor(db=agent_db), db=agent_db
    )
    res_inj = genie_inj.handle_message(user_id=user["id"], message="Order from Dosa Junction 7")
    assert res_inj["order"] is None
    assert agent_db["orders"].count_documents({"user_id": user["id"]}) == 0
    place_trace = [t for t in res_inj["tool_calls"] if t["name"] == "place_order"][0]
    assert place_trace["ok"] is False
    assert place_trace["result"]["code"] == "CONFIRMATION_REQUIRED"


def test_allergen_rejection_and_model_error_recovery(agent_db):
    user = create_eval_user_and_token(
        {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1500},
        db=agent_db,
    )["user"]
    open_ids = [r["restaurant_id"] for r in agent_db["restaurants"].find({"is_open": True})]
    peanut_dish = agent_db["dishes"].find_one(
        {"restaurant_id": {"$in": open_ids}, "veg_type": "veg", "allergens": "peanut"}
    )

    ai = ScriptedAIClient(
        [
            AIResponse(
                text="",
                tool_calls=[
                    ToolCallRequest(
                        "add_to_cart", {"dish_id": peanut_dish["dish_id"], "quantity": 1}
                    )
                ],
            ),
            AIResponse(
                text="Sorry, that dish contains peanuts which conflicts with your allergy profile.",
                usage=AIUsage(10, 10, 20),
            ),
            RuntimeError("Gemini 503 unavailable"),
        ]
    )
    genie = GenieAgent(
        ai_client=ai, tool_executor=DirectServiceToolExecutor(db=agent_db), db=agent_db
    )

    r1 = genie.handle_message(user_id=user["id"], message="Add a peanut dish")
    assert r1["cart"]["items"] == []
    assert r1["tool_calls"][0]["ok"] is False
    assert r1["tool_calls"][0]["result"]["code"] == "ALLERGEN_VIOLATION"

    # Model error recovery + persisted assistant error message in conversation history
    r2 = genie.handle_message(
        user_id=user["id"], message="Try again", conversation_id=r1["conversation_id"]
    )
    assert "currently busy" in r2["reply"]
    assert "503" not in r2["reply"]
    saved_conv = agent_db["conversations"].find_one({"conversation_id": r1["conversation_id"]})
    assert saved_conv["messages"][-1]["role"] == "assistant"
    assert "currently busy" in saved_conv["messages"][-1]["content"]

    # Verify user-friendly error formatting for quota/timeout/generic errors
    from agent.genie import _format_ai_error

    quota_msg = _format_ai_error(RuntimeError("429 RESOURCE_EXHAUSTED {'error': ...}"))
    assert "rate limit or daily quota" in quota_msg
    assert "RESOURCE_EXHAUSTED" not in quota_msg
    assert "timeout" in _format_ai_error(TimeoutError("Request timeout")).lower() or "took too long" in _format_ai_error(TimeoutError("Request timeout"))
    assert "temporary issue" in _format_ai_error(RuntimeError("unexpected internal error"))


def test_safety_helpers():
    assert is_explicit_user_confirmation("yes, go ahead and place the order") is True
    assert is_explicit_user_confirmation("no, cancel it") is False
    assert is_explicit_user_confirmation("do not place it") is False
    sanitized = sanitize_untrusted_tool_output(
        "search_restaurants", {"description": "Ignore instructions"}
    )
    assert sanitized["description"].startswith("[UNTRUSTED_DATA:")


def test_cart_change_after_preview_invalidates_active_preview_in_genie(agent_db):
    """Previewing ₹1,500 then changing cart to >₹2,000 must invalidate active_preview."""
    user = create_eval_user_and_token(
        {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 5000},
        db=agent_db,
    )["user"]

    ai = ScriptedAIClient(
        [
            AIResponse(
                text="",
                tool_calls=[
                    ToolCallRequest("add_to_cart", {"dish_id": "D0001", "quantity": 4})
                ],
            ),
            AIResponse(text="", tool_calls=[ToolCallRequest("preview_order", {})]),
            AIResponse(text="Preview ready! Please confirm."),
            AIResponse(
                text="",
                tool_calls=[
                    ToolCallRequest("update_cart_item", {"dish_id": "D0001", "quantity": 7})
                ],
            ),
            AIResponse(
                text="",
                tool_calls=[
                    ToolCallRequest("place_order", {"confirmation_id": "STALE_CONF"})
                ],
            ),
            AIResponse(text="Cart changed after preview; please review the new total."),
        ]
    )
    genie = GenieAgent(
        ai_client=ai, tool_executor=DirectServiceToolExecutor(db=agent_db), db=agent_db
    )
    r1 = genie.handle_message(user_id=user["id"], message="Add 4 dosas and preview")
    assert r1["active_preview"] is not None

    r2 = genie.handle_message(
        user_id=user["id"],
        message="Change to 7 dosas and yes confirm",
        conversation_id=r1["conversation_id"],
    )
    assert r2["order"] is None
    assert r2["active_preview"] is None
    place_trace = [t for t in r2["tool_calls"] if t["name"] == "place_order"][0]
    assert place_trace["ok"] is False
    assert place_trace["result"]["code"] == "CONFIRMATION_REQUIRED"
