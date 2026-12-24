"""Repository for MongoDB 'confirmations' collection."""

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


class ConfirmationRepository:
    def __init__(self, db: Database | None = None):
        self.db = db if db is not None else get_db()
        self.col = self.db["confirmations"]

    def create(self, confirmation_data: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        doc = {
            **confirmation_data,
            "used": False,
            "created_at": confirmation_data.get("created_at", now),
        }
        self.col.insert_one(doc)
        return _strip_oid(doc)  # type: ignore[return-value]

    def find_by_id(self, confirmation_id: str) -> dict[str, Any] | None:
        return _strip_oid(self.col.find_one({"confirmation_id": confirmation_id}))

    def consume_atomically(self, confirmation_id: str, user_id: str) -> dict[str, Any] | None:
        """Atomically mark an unused, unexpired confirmation as used for the owner."""
        now = datetime.now(timezone.utc)
        doc = self.col.find_one_and_update(
            {
                "confirmation_id": confirmation_id,
                "user_id": user_id,
                "used": False,
                "expires_at": {"$gt": now},
            },
            {"$set": {"used": True, "used_at": now}},
            return_document=True,
        )
        return _strip_oid(doc)
