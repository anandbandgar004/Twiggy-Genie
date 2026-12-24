"""Repository for MongoDB 'carts' collection."""

from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database

from core.repositories.mongo import get_db


def _strip_oid(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    out = dict(doc)
    out.pop("_id", None)
    return out


class CartRepository:
    def __init__(self, db: Database | None = None):
        self.db = db if db is not None else get_db()
        self.col = self.db["carts"]

    def get_by_user(self, user_id: str) -> dict[str, Any] | None:
        return _strip_oid(self.col.find_one({"user_id": user_id}))

    def upsert_cart(
        self,
        user_id: str,
        restaurant_id: str | None,
        items: list[dict[str, Any]],
        subtotal: float,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        doc = self.col.find_one_and_update(
            {"user_id": user_id},
            {
                "$set": {
                    "user_id": user_id,
                    "restaurant_id": restaurant_id,
                    "items": items,
                    "subtotal": round(subtotal, 2),
                    "updated_at": now,
                }
            },
            upsert=True,
            return_document=True,
        )
        return _strip_oid(doc)  # type: ignore[return-value]

    def clear_cart(self, user_id: str) -> bool:
        res = self.col.delete_one({"user_id": user_id})
        return res.deleted_count > 0
