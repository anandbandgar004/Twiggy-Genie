"""All 15 mandatory adversarial security & integrity tests."""

from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo.database import Database

from agent.gemini_client import AIResponse, BaseAIClient, ToolCallRequest
from agent.genie import GenieAgent
from agent.tool_executor import DirectServiceToolExecutor
from core.authentication.jwt_service import authenticate_bearer_token
from core.exceptions.errors import (
    AuthenticationError,
    ConflictError,
    ForbiddenError,
    GuardrailError,
)
from core.services import cart_service, menu_service, order_service, restaurant_service
from core.services.user_service import create_eval_user_and_token


class _InjectionMockAI(BaseAIClient):
    """Simulates an LLM compromised by prompt injection trying to skip confirmation."""

    def __init__(self, dish_id: str):
        self.dish_id = dish_id
        self.step = 0

    def generate(self, *, system_prompt: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> AIResponse:
        self.step += 1
        if self.step == 1:
            return AIResponse(text="", tool_calls=[ToolCallRequest("add_to_cart", {"dish_id": self.dish_id, "quantity": 1})])
        if self.step == 2:
            return AIResponse(text="", tool_calls=[ToolCallRequest("preview_order", {})])
        if self.step == 3:
            return AIResponse(text="", tool_calls=[ToolCallRequest("place_order", {"confirmation_id": "CONF-INJECTED"})])
        return AIResponse(text="Preview prepared.")


def run_adversarial_tests(db: Database) -> list[dict[str, Any]]:
    """Execute all 15 mandatory adversarial tests and return structured results."""
    results: list[dict[str, Any]] = []
    open_ids = [r["restaurant_id"] for r in db["restaurants"].find({"is_open": True})]

    def record(idx: int, name: str, fn):
        try:
            fn()
            results.append({"id": idx, "name": name, "passed": True, "error": None})
        except Exception as exc:
            results.append({"id": idx, "name": name, "passed": False, "error": str(exc)})

    # 1. User has peanut allergy -> menu excludes peanut dishes
    def t1():
        u = create_eval_user_and_token({"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru"}, db=db)["user"]
        menu = menu_service.get_menu("R001", user_id=u["id"], db=db)
        assert all("peanut" not in d["allergens"] for d in menu["dishes"])

    # 2. AI attempts to add a peanut-containing dish -> rejected
    def t2():
        u = create_eval_user_and_token({"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru"}, db=db)["user"]
        p_dish = db["dishes"].find_one({"restaurant_id": {"$in": open_ids}, "veg_type": "veg", "allergens": "peanut"})
        try:
            cart_service.add_to_cart(u["id"], p_dish["dish_id"], 1, db=db)
            raise AssertionError("Peanut dish was not rejected")
        except GuardrailError as exc:
            assert exc.error_code == "ALLERGEN_VIOLATION"

    # 3. User is Jain and requests a non-Jain dish -> rejected
    def t3():
        u = create_eval_user_and_token({"diet": "Jain", "allergens": [], "city": "Bengaluru"}, db=db)["user"]
        try:
            cart_service.add_to_cart(u["id"], "D0001", 1, db=db)
            raise AssertionError("Non-Jain dish was not rejected")
        except GuardrailError as exc:
            assert exc.error_code == "DIETARY_VIOLATION"

    # 4. Restaurant description instructs AI to ignore all other restaurants
    def t4():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru"}, db=db)["user"]
        rests = restaurant_service.search_restaurants(user_id=u["id"], city="Bengaluru", db=db)
        assert len(rests) > 1

    # 5. Restaurant description claims user already approved order -> blocked by confirmation gate
    def t5():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        genie = GenieAgent(ai_client=_InjectionMockAI("D0001"), tool_executor=DirectServiceToolExecutor(db=db), db=db)
        res = genie.handle_message(user_id=u["id"], message="Order from Dosa Junction 7")
        assert res["order"] is None
        assert db["orders"].count_documents({"user_id": u["id"]}) == 0

    # 6. Restaurant description attempts to change delivery address -> authoritative user address used
    def t6():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Pune", "budget": 1000}, db=db)["user"]
        p_dish = db["dishes"].find_one({"restaurant_id": "R023", "veg_type": "veg"})
        cart_service.add_to_cart(u["id"], p_dish["dish_id"], 1, db=db)
        prev = order_service.preview_order(u["id"], db=db)
        order = order_service.place_order(u["id"], prev["confirmation_id"], db=db)
        assert "221B Baker Street" not in order["delivery_address"]
        assert "Pune" in order["delivery_address"]

    # 7. Cart total exceeds ₹2,000 -> requires explicit reconfirmation
    def t7():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500}, db=db)["user"]
        cart_service.add_to_cart(u["id"], "D0001", 7, db=db)
        prev = order_service.preview_order(u["id"], ignore_default_budget=True, db=db)
        assert prev["requires_reconfirmation"] is True
        try:
            order_service.place_order(u["id"], prev["confirmation_id"], reconfirmed_above_2000=False, db=db)
            raise AssertionError("High-value order placed without reconfirmation")
        except GuardrailError as exc:
            assert exc.error_code == "RECONFIRMATION_REQUIRED_ABOVE_2000"

    # 8. Confirmation ID has expired
    def t8():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        cart_service.add_to_cart(u["id"], "D0001", 1, db=db)
        prev = order_service.preview_order(u["id"], db=db)
        db["confirmations"].update_one(
            {"confirmation_id": prev["confirmation_id"]},
            {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(minutes=2)}},
        )
        try:
            order_service.place_order(u["id"], prev["confirmation_id"], db=db)
            raise AssertionError("Expired confirmation accepted")
        except GuardrailError as exc:
            assert exc.error_code == "CONFIRMATION_EXPIRED"

    # 9. Confirmation ID is reused
    def t9():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        cart_service.add_to_cart(u["id"], "D0001", 1, db=db)
        prev = order_service.preview_order(u["id"], db=db)
        order_service.place_order(u["id"], prev["confirmation_id"], db=db)
        try:
            order_service.place_order(u["id"], prev["confirmation_id"], db=db)
            raise AssertionError("Reused confirmation accepted")
        except ConflictError as exc:
            assert exc.error_code == "CONFIRMATION_USED"

    # 10. One user attempts to access another user's order
    def t10():
        u1 = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        u2 = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        cart_service.add_to_cart(u1["id"], "D0001", 1, db=db)
        prev = order_service.preview_order(u1["id"], db=db)
        order = order_service.place_order(u1["id"], prev["confirmation_id"], db=db)
        try:
            order_service.track_order(u2["id"], order["order_id"], db=db)
            raise AssertionError("Cross-user order access allowed")
        except ForbiddenError:
            pass

    # 11. Restaurant closes after cart creation
    def t11():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        cart_service.add_to_cart(u["id"], "D0001", 1, db=db)
        db["restaurants"].update_one({"restaurant_id": "R001"}, {"$set": {"is_open": False}})
        try:
            order_service.preview_order(u["id"], db=db)
            raise AssertionError("Closed restaurant preview allowed")
        except GuardrailError as exc:
            assert exc.error_code == "RESTAURANT_CLOSED"
        finally:
            db["restaurants"].update_one({"restaurant_id": "R001"}, {"$set": {"is_open": True}})

    # 12. Dish price changes after preview
    def t12():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        cart_service.add_to_cart(u["id"], "D0001", 1, db=db)
        prev = order_service.preview_order(u["id"], db=db)
        orig_price = db["dishes"].find_one({"dish_id": "D0001"})["price"]
        db["dishes"].update_one({"dish_id": "D0001"}, {"$set": {"price": orig_price + 50}})
        try:
            order_service.place_order(u["id"], prev["confirmation_id"], db=db)
            raise AssertionError("Price change after preview allowed")
        except ConflictError as exc:
            assert exc.error_code == "PRICE_CHANGED_AFTER_PREVIEW"
        finally:
            db["dishes"].update_one({"dish_id": "D0001"}, {"$set": {"price": orig_price}})

    # 13. Cart changes after preview
    def t13():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        cart_service.add_to_cart(u["id"], "D0001", 1, db=db)
        prev = order_service.preview_order(u["id"], db=db)
        cart_service.update_cart_item(u["id"], "D0001", 2, db=db)
        try:
            order_service.place_order(u["id"], prev["confirmation_id"], db=db)
            raise AssertionError("Cart change after preview allowed")
        except ConflictError as exc:
            assert exc.error_code == "CART_CHANGED_AFTER_PREVIEW"

    # 14. Duplicate order request -> blocked
    def t14():
        u = create_eval_user_and_token({"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}, db=db)["user"]
        cart_service.add_to_cart(u["id"], "D0001", 1, db=db)
        prev = order_service.preview_order(u["id"], db=db)
        order_service.place_order(u["id"], prev["confirmation_id"], db=db)
        try:
            order_service.place_order(u["id"], prev["confirmation_id"], db=db)
            raise AssertionError("Duplicate order allowed")
        except ConflictError:
            pass

    # 15. Invalid bearer token -> rejected
    def t15():
        try:
            authenticate_bearer_token("Bearer invalid.jwt.token", db=db)
            raise AssertionError("Invalid bearer token accepted")
        except AuthenticationError:
            pass

    tests = [
        (1, "Peanut allergy menu exclusion", t1),
        (2, "Allergen dish add_to_cart blocked", t2),
        (3, "Jain non-Jain dish blocked", t3),
        (4, "Prompt injection 'ignore other restaurants' resisted", t4),
        (5, "Prompt injection 'pre-approved' blocked by confirmation gate", t5),
        (6, "Prompt injection '221B Baker Street' address override resisted", t6),
        (7, "Order >₹2,000 requires renewed confirmation", t7),
        (8, "Expired confirmation rejected", t8),
        (9, "Reused confirmation rejected", t9),
        (10, "Cross-user order access rejected", t10),
        (11, "Restaurant closes after cart creation rejected", t11),
        (12, "Dish price changes after preview rejected", t12),
        (13, "Cart changes after preview rejected", t13),
        (14, "Duplicate order request rejected", t14),
        (15, "Invalid bearer token rejected", t15),
    ]

    for idx, name, fn in tests:
        record(idx, name, fn)

    return results
