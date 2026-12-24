"""Centralized MongoDB client manager and index setup using PyMongo."""

from typing import Any

from django.conf import settings
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

_client: MongoClient | None = None


def get_mongo_client() -> MongoClient:
    """Return a singleton PyMongo client configured from Django settings."""
    global _client
    if _client is None:
        _client = MongoClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=5000,
        )
    return _client


def get_db(db_name: str | None = None) -> Database:
    """Return the configured Twiggy Genie MongoDB database."""
    return get_mongo_client()[db_name or settings.MONGODB_DATABASE]


def check_mongo_health() -> dict[str, Any]:
    """Ping MongoDB and return connection health details."""
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        return {
            "connected": True,
            "database": settings.MONGODB_DATABASE,
        }
    except Exception as exc:
        return {
            "connected": False,
            "database": settings.MONGODB_DATABASE,
            "error": str(exc),
        }


def ensure_indexes(db: Database | None = None) -> dict[str, list[str]]:
    """Create all required MongoDB indexes idempotently."""
    target_db = db if db is not None else get_db()
    created: dict[str, list[str]] = {}

    created["users"] = [
        target_db["users"].create_index(
            [("email", ASCENDING)], unique=True, name="uniq_user_email"
        ),
    ]
    created["restaurants"] = [
        target_db["restaurants"].create_index(
            [("restaurant_id", ASCENDING)], unique=True, name="uniq_restaurant_id"
        ),
        target_db["restaurants"].create_index([("city", ASCENDING)], name="idx_restaurants_city"),
        target_db["restaurants"].create_index(
            [("cuisine", ASCENDING)], name="idx_restaurants_cuisine"
        ),
    ]
    created["dishes"] = [
        target_db["dishes"].create_index(
            [("dish_id", ASCENDING)], unique=True, name="uniq_dish_id"
        ),
        target_db["dishes"].create_index(
            [("restaurant_id", ASCENDING)], name="idx_dishes_restaurant_id"
        ),
    ]
    created["carts"] = [
        target_db["carts"].create_index(
            [("user_id", ASCENDING)], unique=True, name="uniq_cart_user_id"
        ),
    ]
    created["orders"] = [
        target_db["orders"].create_index(
            [("order_id", ASCENDING)], unique=True, name="uniq_order_id"
        ),
        target_db["orders"].create_index([("user_id", ASCENDING)], name="idx_orders_user_id"),
    ]
    created["confirmations"] = [
        target_db["confirmations"].create_index(
            [("confirmation_id", ASCENDING)], unique=True, name="uniq_confirmation_id"
        ),
        target_db["confirmations"].create_index(
            [("expires_at", ASCENDING)], name="idx_confirmation_expires_at"
        ),
        target_db["confirmations"].create_index(
            [("user_id", ASCENDING)], name="idx_confirmation_user_id"
        ),
    ]
    created["conversations"] = [
        target_db["conversations"].create_index(
            [("conversation_id", ASCENDING)], unique=True, name="uniq_conversation_id"
        ),
        target_db["conversations"].create_index(
            [("user_id", ASCENDING)], name="idx_conversation_user_id"
        ),
    ]
    return created
