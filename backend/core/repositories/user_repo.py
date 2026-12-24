"""Repository for MongoDB 'users' collection."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.database import Database

from core.repositories.mongo import get_db


def _serialize_user(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    return out


class UserRepository:
    def __init__(self, db: Database | None = None):
        self.db = db if db is not None else get_db()
        self.col = self.db["users"]

    def create(self, user_data: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        doc = {
            **user_data,
            "created_at": user_data.get("created_at", now),
            "updated_at": user_data.get("updated_at", now),
        }
        result = self.col.insert_one(doc)
        doc["_id"] = result.inserted_id
        return _serialize_user(doc)  # type: ignore[return-value]

    def find_by_email(self, email: str) -> dict[str, Any] | None:
        return _serialize_user(self.col.find_one({"email": email.lower().strip()}))

    def find_by_id(self, user_id: str) -> dict[str, Any] | None:
        try:
            oid = ObjectId(user_id)
        except Exception:
            return None
        return _serialize_user(self.col.find_one({"_id": oid}))

    def update_by_id(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        try:
            oid = ObjectId(user_id)
        except Exception:
            return None
        updates_clean = {**updates, "updated_at": datetime.now(timezone.utc)}
        doc = self.col.find_one_and_update(
            {"_id": oid},
            {"$set": updates_clean},
            return_document=True,
        )
        return _serialize_user(doc)
