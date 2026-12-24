"""Repository for MongoDB 'conversations' collection."""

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


class ConversationRepository:
    def __init__(self, db: Database | None = None):
        self.db = db if db is not None else get_db()
        self.col = self.db["conversations"]

    def create(self, conv_data: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        doc = {
            **conv_data,
            "messages": conv_data.get("messages", []),
            "active_preview": conv_data.get("active_preview"),
            "state": conv_data.get("state", {}),
            "created_at": conv_data.get("created_at", now),
            "updated_at": conv_data.get("updated_at", now),
        }
        self.col.insert_one(doc)
        return _strip_oid(doc)  # type: ignore[return-value]

    def find_by_id_and_user(self, conversation_id: str, user_id: str) -> dict[str, Any] | None:
        return _strip_oid(
            self.col.find_one({"conversation_id": conversation_id, "user_id": user_id})
        )

    def list_by_user(self, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
        cursor = self.col.find({"user_id": user_id}).sort("updated_at", DESCENDING).limit(limit)
        return [_strip_oid(doc) for doc in cursor if doc is not None]  # type: ignore[misc]

    def update_state(
        self,
        conversation_id: str,
        user_id: str,
        messages: list[dict[str, Any]],
        active_preview: dict[str, Any] | None = None,
        state: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        updates: dict[str, Any] = {
            "messages": messages,
            "updated_at": datetime.now(timezone.utc),
        }
        if active_preview is not None:
            updates["active_preview"] = active_preview
        if state is not None:
            updates["state"] = state
        doc = self.col.find_one_and_update(
            {"conversation_id": conversation_id, "user_id": user_id},
            {"$set": updates},
            return_document=True,
        )
        return _strip_oid(doc)
