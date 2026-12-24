"""Idempotent dataset importer for Twiggy Genie restaurants and dishes."""

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from pymongo.database import Database

from core.repositories.dish_repo import DishRepository
from core.repositories.mongo import ensure_indexes, get_db
from core.repositories.restaurant_repo import RestaurantRepository
from core.repositories.schemas import DishImportSchema, RestaurantImportSchema


def import_datasets(
    data_dir: Path | str,
    db: Database | None = None,
) -> dict[str, Any]:
    """Validate and idempotently upsert restaurants.json and dishes.json into MongoDB."""
    target_db = db if db is not None else get_db()
    ensure_indexes(target_db)

    data_path = Path(data_dir)
    restaurants_file = data_path / "restaurants.json"
    dishes_file = data_path / "dishes.json"

    with restaurants_file.open("r", encoding="utf-8") as f:
        raw_restaurants = json.load(f)
    with dishes_file.open("r", encoding="utf-8") as f:
        raw_dishes = json.load(f)

    valid_restaurants: list[dict[str, Any]] = []
    rejected_restaurants: list[dict[str, Any]] = []

    for idx, item in enumerate(raw_restaurants):
        try:
            validated = RestaurantImportSchema.model_validate(item)
            valid_restaurants.append(validated.to_mongo_doc())
        except ValidationError as exc:
            rejected_restaurants.append(
                {
                    "index": idx,
                    "id": item.get("id") if isinstance(item, dict) else None,
                    "reason": str(exc),
                }
            )

    rest_repo = RestaurantRepository(target_db)
    rest_stats = rest_repo.upsert_many(valid_restaurants)
    known_restaurant_ids = rest_repo.all_ids()

    valid_dishes: list[dict[str, Any]] = []
    rejected_dishes: list[dict[str, Any]] = []

    for idx, item in enumerate(raw_dishes):
        try:
            validated = DishImportSchema.model_validate(item)
            if validated.restaurant_id not in known_restaurant_ids:
                rejected_dishes.append(
                    {
                        "index": idx,
                        "id": validated.id,
                        "reason": f"Unknown restaurant_id '{validated.restaurant_id}'",
                    }
                )
                continue
            valid_dishes.append(validated.to_mongo_doc())
        except ValidationError as exc:
            rejected_dishes.append(
                {
                    "index": idx,
                    "id": item.get("id") if isinstance(item, dict) else None,
                    "reason": str(exc),
                }
            )

    dish_repo = DishRepository(target_db)
    dish_stats = dish_repo.upsert_many(valid_dishes)

    return {
        "restaurants": {
            "source_count": len(raw_restaurants),
            "valid_count": len(valid_restaurants),
            "rejected_count": len(rejected_restaurants),
            "rejected": rejected_restaurants,
            "db_total": rest_repo.count(),
            "upsert_stats": rest_stats,
        },
        "dishes": {
            "source_count": len(raw_dishes),
            "valid_count": len(valid_dishes),
            "rejected_count": len(rejected_dishes),
            "rejected": rejected_dishes,
            "db_total": dish_repo.count(),
            "upsert_stats": dish_stats,
        },
    }
