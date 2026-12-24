"""Repository for MongoDB 'restaurants' collection."""

from typing import Any

from pymongo import UpdateOne
from pymongo.database import Database

from core.repositories.mongo import get_db


def _strip_oid(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    out = dict(doc)
    out.pop("_id", None)
    return out


class RestaurantRepository:
    def __init__(self, db: Database | None = None):
        self.db = db if db is not None else get_db()
        self.col = self.db["restaurants"]

    def upsert_many(self, docs: list[dict[str, Any]]) -> dict[str, int]:
        if not docs:
            return {"matched": 0, "modified": 0, "upserted": 0}
        ops = [
            UpdateOne(
                {"restaurant_id": d["restaurant_id"]},
                {"$set": d},
                upsert=True,
            )
            for d in docs
        ]
        res = self.col.bulk_write(ops, ordered=False)
        return {
            "matched": res.matched_count,
            "modified": res.modified_count,
            "upserted": len(res.upserted_ids),
        }

    def find_by_id(self, restaurant_id: str) -> dict[str, Any] | None:
        return _strip_oid(self.col.find_one({"restaurant_id": restaurant_id}))

    def search(self, query: dict[str, Any], limit: int = 50) -> list[dict[str, Any]]:
        cursor = self.col.find(query).sort("rating", -1).limit(limit)
        return [_strip_oid(doc) for doc in cursor if doc is not None]  # type: ignore[misc]

    def count(self, query: dict[str, Any] | None = None) -> int:
        return self.col.count_documents(query or {})

    def all_ids(self) -> set[str]:
        return {doc["restaurant_id"] for doc in self.col.find({}, {"restaurant_id": 1, "_id": 0})}
