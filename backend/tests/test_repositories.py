"""Repository and dataset import unit tests (uses isolated twiggy_genie_test DB)."""

import json
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from core.repositories.cart_repo import CartRepository
from core.repositories.confirmation_repo import ConfirmationRepository
from core.repositories.conversation_repo import ConversationRepository
from core.repositories.dish_repo import DishRepository
from core.repositories.mongo import ensure_indexes, get_mongo_client
from core.repositories.order_repo import OrderRepository
from core.repositories.restaurant_repo import RestaurantRepository
from core.repositories.user_repo import UserRepository
from core.utils.import_dataset import import_datasets
from django.conf import settings
from pymongo.errors import DuplicateKeyError


@pytest.fixture(scope="module")
def test_db():
    client = get_mongo_client()
    db_name = f"{settings.MONGODB_DATABASE}_phase2_test"
    client.drop_database(db_name)
    db = client[db_name]
    ensure_indexes(db)
    yield db
    client.drop_database(db_name)


def test_indexes_created(test_db):
    expected_collections = {
        "users": "uniq_user_email",
        "restaurants": "uniq_restaurant_id",
        "dishes": "uniq_dish_id",
        "carts": "uniq_cart_user_id",
        "orders": "uniq_order_id",
        "confirmations": "uniq_confirmation_id",
        "conversations": "uniq_conversation_id",
    }
    for col_name, idx_name in expected_collections.items():
        indexes = test_db[col_name].index_information()
        assert idx_name in indexes, f"Missing index {idx_name} on {col_name}"


def test_idempotent_dataset_import_and_integrity(test_db):
    data_dir = Path(settings.PROJECT_ROOT) / "data"
    report1 = import_datasets(data_dir, db=test_db)
    assert report1["restaurants"]["source_count"] == 120
    assert report1["restaurants"]["valid_count"] == 120
    assert report1["restaurants"]["rejected_count"] == 0
    assert report1["restaurants"]["db_total"] == 120

    assert report1["dishes"]["source_count"] == 3000
    assert report1["dishes"]["valid_count"] == 3000
    assert report1["dishes"]["rejected_count"] == 0
    assert report1["dishes"]["db_total"] == 3000

    # Re-run import to verify idempotency (no duplicates)
    report2 = import_datasets(data_dir, db=test_db)
    assert report2["restaurants"]["db_total"] == 120
    assert report2["dishes"]["db_total"] == 3000

    # Verify preserved IDs
    rest_repo = RestaurantRepository(test_db)
    dish_repo = DishRepository(test_db)
    assert rest_repo.find_by_id("R001")["name"] == "Chaat Hub 1"
    d1 = dish_repo.find_by_id("D0001")
    assert d1["restaurant_id"] == "R001"
    assert len(dish_repo.find_by_restaurant("R001")) == 25


def test_import_rejects_invalid_records_with_reasons(test_db):
    client = get_mongo_client()
    bad_db = client[f"{settings.MONGODB_DATABASE}_bad_import_test"]
    client.drop_database(bad_db.name)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "restaurants.json").write_text(
                json.dumps(
                    [
                        {
                            "id": "R999",
                            "name": "Valid Rest",
                            "city": "Pune",
                            "cuisine": "Healthy",
                            "description": "Fresh",
                            "lat": 18.5,
                            "lng": 73.8,
                            "rating": 4.5,
                            "open_hours": "10:00-23:00",
                            "is_open": True,
                            "price_band": 2,
                        },
                        {"id": "", "name": "Missing ID"},
                    ]
                ),
                encoding="utf-8",
            )
            (tmp_path / "dishes.json").write_text(
                json.dumps(
                    [
                        {
                            "id": "D9999",
                            "restaurant_id": "R_UNKNOWN",
                            "name": "Orphan Dish",
                            "veg_type": "veg",
                            "jain_friendly": True,
                            "spice_level": 2,
                            "allergens": [],
                            "price": 150,
                            "prep_minutes": 15,
                            "rating": 4.0,
                        }
                    ]
                ),
                encoding="utf-8",
            )
            report = import_datasets(tmp_path, db=bad_db)
            assert report["restaurants"]["rejected_count"] == 1
            assert report["dishes"]["rejected_count"] == 1
            assert "Unknown restaurant_id" in report["dishes"]["rejected"][0]["reason"]
    finally:
        client.drop_database(bad_db.name)


def test_user_cart_confirmation_order_conversation_repos(test_db):
    user_repo = UserRepository(test_db)
    u = user_repo.create(
        {
            "name": "Test User",
            "email": "repo_test@example.com",
            "password_hash": "hashed",
            "city": "Pune",
            "address": "FC Road",
            "delivery_coordinates": {"lat": 18.52, "lng": 73.84},
            "diet": "veg",
            "allergens": ["peanut"],
            "default_budget": 500,
        }
    )
    assert u["id"]
    with pytest.raises(DuplicateKeyError):
        user_repo.create(
            {
                "name": "Dup",
                "email": "repo_test@example.com",
                "password_hash": "hashed",
                "city": "Pune",
                "delivery_coordinates": {"lat": 18.52, "lng": 73.84},
            }
        )

    cart_repo = CartRepository(test_db)
    cart = cart_repo.upsert_cart(
        u["id"], "R001", [{"dish_id": "D0001", "qty": 1, "price": 343}], 343.0
    )
    assert cart["subtotal"] == 343.0

    conf_repo = ConfirmationRepository(test_db)
    conf = conf_repo.create(
        {
            "confirmation_id": "CONF-123",
            "user_id": u["id"],
            "cart_snapshot": cart,
            "total": 343.0,
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10),
        }
    )
    assert conf["used"] is False
    consumed = conf_repo.consume_atomically("CONF-123", u["id"])
    assert consumed is not None and consumed["used"] is True
    assert conf_repo.consume_atomically("CONF-123", u["id"]) is None

    order_repo = OrderRepository(test_db)
    order = order_repo.create(
        {
            "order_id": "ORD-123",
            "user_id": u["id"],
            "restaurant_id": "R001",
            "items_snapshot": cart["items"],
            "subtotal": 343.0,
            "delivery_fee": 30.0,
            "total": 373.0,
            "delivery_address": "FC Road",
            "eta": 25,
            "status": "PLACED",
        }
    )
    assert order["status"] == "PLACED"
    assert order_repo.find_by_id_and_user("ORD-123", "other_user") is None

    conv_repo = ConversationRepository(test_db)
    conv = conv_repo.create({"conversation_id": "CONV-123", "user_id": u["id"]})
    assert conv["messages"] == []
    updated = conv_repo.update_state("CONV-123", u["id"], [{"role": "user", "content": "hi"}])
    assert len(updated["messages"]) == 1
