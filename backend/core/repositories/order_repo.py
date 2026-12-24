"""Repository for MongoDB 'orders' collection."""

from datetime import datetime, timezone
from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from core.repositories.mongo import get_db


def _strip_oid(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    out = dict(doc)
    out.pop("_id", None)
    return out


class OrderRepository:
    def __init__(self, db: Database | None = None):
        self.db = db if db is not None else get_db()
        self.col = self.db["orders"]

    def create(self, order_data: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        doc = {
            **order_data,
            "created_at": order_data.get("created_at", now),
            "updated_at": order_data.get("updated_at", now),
        }
        self.col.insert_one(doc)
        return _strip_oid(doc)  # type: ignore[return-value]

    def find_by_id(self, order_id: str) -> dict[str, Any] | None:
        return _strip_oid(self.col.find_one({"order_id": order_id}))

    def find_by_id_and_user(self, order_id: str, user_id: str) -> dict[str, Any] | None:
        return _strip_oid(self.col.find_one({"order_id": order_id, "user_id": user_id}))

    def list_by_user(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        cursor = self.col.find({"user_id": user_id}).sort("created_at", DESCENDING).limit(limit)
        return [_strip_oid(doc) for doc in cursor if doc is not None]  # type: ignore[misc]

    def find_active_orders(self, active_statuses: list[str]) -> list[dict[str, Any]]:
        cursor = self.col.find({"status": {"$in": active_statuses}})
        return [_strip_oid(doc) for doc in cursor if doc is not None]  # type: ignore[misc]

    def update_status(
        self, order_id: str, expected_status: str, new_status: str
    ) -> dict[str, Any] | None:
        doc = self.col.find_one_and_update(
            {"order_id": order_id, "status": expected_status},
            {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc)}},
            return_document=True,
        )
        return _strip_oid(doc)
