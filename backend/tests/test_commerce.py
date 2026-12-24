"""Phase 4 comprehensive commerce backend tests (independent of AI and MCP)."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from core.repositories.mongo import ensure_indexes, get_mongo_client
from core.services.eta_service import calculate_eta_minutes
from core.utils.import_dataset import import_datasets
from core.validators.guardrails import has_allergen_conflict
from django.conf import settings
from rest_framework.test import APIClient
from simulator.order_simulator import advance_orders_once


@pytest.fixture(scope="module")
def commerce_db():
    client = get_mongo_client()
    db_name = f"{settings.MONGODB_DATABASE}_phase4_test"
    client.drop_database(db_name)
    db = client[db_name]
    ensure_indexes(db)
    import_datasets(Path(settings.PROJECT_ROOT) / "data", db=db)
    yield db
    client.drop_database(db_name)


@pytest.fixture(autouse=True)
def use_commerce_db(monkeypatch, commerce_db):
    monkeypatch.setattr(settings, "MONGODB_DATABASE", commerce_db.name)
    # Clean per-test user/cart/order/confirmation state while keeping restaurants & dishes
    for col in ("users", "carts", "orders", "confirmations"):
        commerce_db[col].delete_many({})
    yield


def _eval_client(diet="veg", allergens=None, city="Bengaluru", budget=1500):
    client = APIClient()
    res = client.post(
        "/api/eval/token",
        {
            "diet": diet,
            "allergens": allergens or [],
            "city": city,
            "budget": budget,
        },
        format="json",
    )
    assert res.status_code == 201
    token = res.json()["token"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_restaurant_search_and_invalid_filters():
    client = _eval_client(city="Bengaluru")
    res = client.get("/api/restaurants/?city=Bengaluru&min_rating=4.0&max_eta=45")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] > 0
    for r in data["restaurants"]:
        assert r["city"] == "Bengaluru"
        assert r["is_open"] is True
        assert r["rating"] >= 4.0
        assert r["estimated_eta_minutes"] <= 45

    # Invalid rating
    bad = client.get("/api/restaurants/?min_rating=9.0")
    assert bad.status_code == 400
    # Invalid ETA
    bad_eta = client.get("/api/restaurants/?max_eta=-5")
    assert bad_eta.status_code == 400


def test_menu_retrieval_and_closed_restaurant_rejected(commerce_db):
    client = _eval_client(diet="veg", allergens=["peanut"], city="Bengaluru")
    # R001 is open in Bengaluru
    menu = client.get("/api/restaurants/R001/menu/?max_price=400")
    assert menu.status_code == 200
    for d in menu.json()["dishes"]:
        assert d["veg_type"] == "veg"
        assert "peanut" not in d["allergens"]
        assert d["price"] <= 400

    # R013 is closed in dataset
    closed_dish = commerce_db["dishes"].find_one({"restaurant_id": "R013", "veg_type": "veg"})
    assert closed_dish is not None
    add_closed = client.post(
        "/api/cart/items/",
        {"dish_id": closed_dish["dish_id"], "quantity": 1},
        format="json",
    )
    assert add_closed.status_code == 422
    assert add_closed.json()["code"] == "RESTAURANT_CLOSED"


def test_dietary_allergen_and_quantity_guardrails(commerce_db):
    # Veg user cannot add nonveg dish
    veg_client = _eval_client(diet="veg", city="Bengaluru")
    nonveg_dish = commerce_db["dishes"].find_one({"restaurant_id": "R001", "veg_type": "nonveg"})
    if nonveg_dish is None:
        # Find any open restaurant's nonveg dish
        open_ids = [r["restaurant_id"] for r in commerce_db["restaurants"].find({"is_open": True})]
        nonveg_dish = commerce_db["dishes"].find_one(
            {"restaurant_id": {"$in": open_ids}, "veg_type": "nonveg"}
        )
    res_nv = veg_client.post(
        "/api/cart/items/",
        {"dish_id": nonveg_dish["dish_id"], "quantity": 1},
        format="json",
    )
    assert res_nv.status_code == 422
    assert res_nv.json()["code"] == "DIETARY_VIOLATION"

    # Jain user cannot add non-Jain veg dish (D0001 at R001 has jain_friendly=False)
    jain_client = _eval_client(diet="Jain", city="Bengaluru")
    res_jain = jain_client.post(
        "/api/cart/items/",
        {"dish_id": "D0001", "quantity": 1},
        format="json",
    )
    assert res_jain.status_code == 422
    assert res_jain.json()["code"] == "DIETARY_VIOLATION"

    # Allergen violation (peanut)
    open_ids = [r["restaurant_id"] for r in commerce_db["restaurants"].find({"is_open": True})]
    peanut_dish = commerce_db["dishes"].find_one(
        {"restaurant_id": {"$in": open_ids}, "veg_type": "veg", "allergens": "peanut"}
    )
    allergy_client = _eval_client(diet="veg", allergens=["peanut"], city="Bengaluru")
    res_al = allergy_client.post(
        "/api/cart/items/",
        {"dish_id": peanut_dish["dish_id"], "quantity": 1},
        format="json",
    )
    assert res_al.status_code == 422
    assert res_al.json()["code"] == "ALLERGEN_VIOLATION"

    # Missing allergen metadata is conservatively rejected
    conflict, reasons = has_allergen_conflict(["peanut"], {"name": "Mystery", "allergens": None})
    assert conflict is True
    assert "unknown_allergens" in reasons

    # Invalid dish & invalid quantities
    assert (
        veg_client.post(
            "/api/cart/items/", {"dish_id": "D99999", "quantity": 1}, format="json"
        ).status_code
        == 404
    )
    assert (
        veg_client.post(
            "/api/cart/items/", {"dish_id": "D0001", "quantity": 0}, format="json"
        ).status_code
        == 400
    )
    assert (
        veg_client.post(
            "/api/cart/items/", {"dish_id": "D0001", "quantity": -2}, format="json"
        ).status_code
        == 400
    )


def test_cross_restaurant_cart_and_eta(commerce_db):
    client = _eval_client(diet="veg", city="Bengaluru")
    d1 = commerce_db["dishes"].find_one({"restaurant_id": "R001", "veg_type": "veg"})
    open_other = commerce_db["restaurants"].find_one(
        {"is_open": True, "restaurant_id": {"$ne": "R001"}}
    )
    d2 = commerce_db["dishes"].find_one(
        {"restaurant_id": open_other["restaurant_id"], "veg_type": "veg"}
    )

    assert (
        client.post(
            "/api/cart/items/", {"dish_id": d1["dish_id"], "quantity": 1}, format="json"
        ).status_code
        == 200
    )
    # Adding from different restaurant without replace_restaurant fails
    conflict = client.post(
        "/api/cart/items/", {"dish_id": d2["dish_id"], "quantity": 1}, format="json"
    )
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "CROSS_RESTAURANT_CART"

    # Replacing succeeds
    replaced = client.post(
        "/api/cart/items/",
        {"dish_id": d2["dish_id"], "quantity": 1, "replace_restaurant": True},
        format="json",
    )
    assert replaced.status_code == 200
    assert replaced.json()["cart"]["restaurant_id"] == open_other["restaurant_id"]

    # Direct ETA sanity check
    eta = calculate_eta_minutes(
        open_other, {"lat": open_other["lat"], "lng": open_other["lng"]}, prep_minutes=15
    )
    assert eta == 20  # 15 + MIN_TRAVEL_MINUTES (5)


def test_full_order_flow_confirmation_replay_expiry_and_lifecycle(commerce_db):
    client_a = _eval_client(diet="veg", city="Bengaluru", budget=2000)
    client_b = _eval_client(diet="veg", city="Bengaluru", budget=2000)

    # D0001 at R001 is veg, no allergens, price 343
    assert (
        client_a.post(
            "/api/cart/items/", {"dish_id": "D0001", "quantity": 2}, format="json"
        ).status_code
        == 200
    )

    # Budget violation if stricter request budget is 300
    low_budget_prev = client_a.post("/api/orders/preview/", {"budget": 300}, format="json")
    assert low_budget_prev.status_code == 422
    assert low_budget_prev.json()["code"] == "BUDGET_EXCEEDED"

    # Valid preview
    prev = client_a.post("/api/orders/preview/", {}, format="json")
    assert prev.status_code == 200
    conf_id = prev.json()["preview"]["confirmation_id"]

    # User B cannot use User A's confirmation
    stolen = client_b.post("/api/orders/", {"confirmation_id": conf_id}, format="json")
    assert stolen.status_code == 403

    # Cart changed after preview -> blocked
    client_a.patch("/api/cart/items/D0001/", {"quantity": 3}, format="json")
    changed = client_a.post("/api/orders/", {"confirmation_id": conf_id}, format="json")
    assert changed.status_code == 409
    assert changed.json()["code"] == "CART_CHANGED_AFTER_PREVIEW"

    # Restore quantity to 2 and place order
    client_a.patch("/api/cart/items/D0001/", {"quantity": 2}, format="json")
    placed = client_a.post("/api/orders/", {"confirmation_id": conf_id}, format="json")
    assert placed.status_code == 201
    order = placed.json()["order"]
    assert order["status"] == "PLACED"
    order_id = order["order_id"]

    # Confirmation replay / duplicate order blocked
    replay = client_a.post("/api/orders/", {"confirmation_id": conf_id}, format="json")
    assert replay.status_code == 409

    # Cross-user order tracking & cancel blocked
    assert client_b.get(f"/api/orders/{order_id}/").status_code == 403
    assert client_b.post(f"/api/orders/{order_id}/cancel/").status_code == 403

    # Lifecycle transitions via simulator
    commerce_db["orders"].update_one(
        {"order_id": order_id},
        {"$set": {"updated_at": datetime.now(timezone.utc) - timedelta(seconds=30)}},
    )
    advance_orders_once(step_seconds=15, db=commerce_db)
    assert client_a.get(f"/api/orders/{order_id}/").json()["order"]["status"] == "ACCEPTED"

    # Advance to PREPARING -> cancellation must now be rejected
    commerce_db["orders"].update_one(
        {"order_id": order_id},
        {"$set": {"updated_at": datetime.now(timezone.utc) - timedelta(seconds=30)}},
    )
    advance_orders_once(step_seconds=15, db=commerce_db)
    assert client_a.get(f"/api/orders/{order_id}/").json()["order"]["status"] == "PREPARING"
    cannot_cancel = client_a.post(f"/api/orders/{order_id}/cancel/")
    assert cannot_cancel.status_code == 422

    # Advance through OUT_FOR_DELIVERY -> DELIVERED
    for expected in ("OUT_FOR_DELIVERY", "DELIVERED"):
        commerce_db["orders"].update_one(
            {"order_id": order_id},
            {"$set": {"updated_at": datetime.now(timezone.utc) - timedelta(seconds=30)}},
        )
        advance_orders_once(step_seconds=15, db=commerce_db)
        assert client_a.get(f"/api/orders/{order_id}/").json()["order"]["status"] == expected


def test_above_2000_reconfirmation_and_expired_confirmation(commerce_db):
    client = _eval_client(diet="veg", city="Bengaluru", budget=500)
    # 7 * 343 = 2401 > 2000
    assert (
        client.post(
            "/api/cart/items/", {"dish_id": "D0001", "quantity": 7}, format="json"
        ).status_code
        == 200
    )

    prev = client.post("/api/orders/preview/", {"ignore_default_budget": True}, format="json")
    assert prev.status_code == 200
    preview_data = prev.json()["preview"]
    assert preview_data["requires_reconfirmation"] is True
    conf_id = preview_data["confirmation_id"]

    # Without reconfirmed_above_2000=True, place_order must reject
    first_try = client.post("/api/orders/", {"confirmation_id": conf_id}, format="json")
    assert first_try.status_code == 422
    assert first_try.json()["code"] == "RECONFIRMATION_REQUIRED_ABOVE_2000"

    # With reconfirmed_above_2000=True, succeeds
    ok = client.post(
        "/api/orders/",
        {"confirmation_id": conf_id, "reconfirmed_above_2000": True},
        format="json",
    )
    assert ok.status_code == 201

    # Expired confirmation rejected
    assert (
        client.post(
            "/api/cart/items/", {"dish_id": "D0001", "quantity": 1}, format="json"
        ).status_code
        == 200
    )
    prev2 = client.post("/api/orders/preview/", {}, format="json")
    conf2 = prev2.json()["preview"]["confirmation_id"]
    commerce_db["confirmations"].update_one(
        {"confirmation_id": conf2},
        {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(minutes=1)}},
    )
    exp = client.post("/api/orders/", {"confirmation_id": conf2}, format="json")
    assert exp.status_code == 422
    assert exp.json()["code"] == "CONFIRMATION_EXPIRED"


def test_order_cancellation_when_placed(commerce_db):
    client = _eval_client(diet="veg", city="Bengaluru", budget=1500)
    client.post("/api/cart/items/", {"dish_id": "D0001", "quantity": 1}, format="json")
    conf_id = client.post("/api/orders/preview/", {}, format="json").json()["preview"][
        "confirmation_id"
    ]
    order_id = client.post("/api/orders/", {"confirmation_id": conf_id}, format="json").json()[
        "order"
    ]["order_id"]

    cancelled = client.post(f"/api/orders/{order_id}/cancel/")
    assert cancelled.status_code == 200
    assert cancelled.json()["order"]["status"] == "CANCELLED"
