"""Shared restaurant search service."""

from typing import Any

from pymongo.database import Database

from core.exceptions.errors import ValidationError
from core.repositories.dish_repo import DishRepository
from core.repositories.restaurant_repo import RestaurantRepository
from core.repositories.user_repo import UserRepository
from core.services.eta_service import calculate_eta_minutes
from core.utils.geo import get_city_coordinates, normalize_city
from core.validators.guardrails import has_allergen_conflict, is_diet_compatible


def search_restaurants(
    user_id: str | None = None,
    *,
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = None,
    is_open: bool | None = True,
    max_price_band: int | None = None,
    max_eta: int | None = None,
    diet: str | None = None,
    query_text: str | None = None,
    limit: int = 20,
    db: Database | None = None,
) -> list[dict[str, Any]]:
    """Search restaurants with dietary, rating, availability, price band, and ETA filters."""
    if min_rating is not None and (min_rating < 0 or min_rating > 5):
        raise ValidationError("min_rating must be between 0 and 5.")
    if max_price_band is not None and (max_price_band < 1 or max_price_band > 4):
        raise ValidationError("max_price_band must be between 1 and 4.")
    if max_eta is not None and max_eta <= 0:
        raise ValidationError("max_eta must be positive.")

    user = UserRepository(db).find_by_id(user_id) if user_id else None
    effective_city = normalize_city(city) if city else (user["city"] if user else None)
    effective_diet = diet or (user["diet"] if user else None)
    user_allergens = user.get("allergens", []) if user else []
    delivery_coords = (
        user["delivery_coordinates"]
        if user
        else get_city_coordinates(effective_city or "Bengaluru")
    )

    mongo_query: dict[str, Any] = {}
    if effective_city:
        mongo_query["city"] = {"$regex": f"^{effective_city}$", "$options": "i"}
    if cuisine:
        mongo_query["cuisine"] = {"$regex": cuisine.strip(), "$options": "i"}
    if is_open is not None:
        mongo_query["is_open"] = bool(is_open)
    if min_rating is not None:
        mongo_query["rating"] = {"$gte": float(min_rating)}
    if max_price_band is not None:
        mongo_query["price_band"] = {"$lte": int(max_price_band)}
    if query_text:
        mongo_query["name"] = {"$regex": query_text.strip(), "$options": "i"}

    rest_repo = RestaurantRepository(db)
    dish_repo = DishRepository(db)
    candidates = rest_repo.search(mongo_query, limit=120)

    results: list[dict[str, Any]] = []
    for rest in candidates:
        dishes = dish_repo.find_by_restaurant(rest["restaurant_id"])
        # Filter dishes by user's diet and allergens if user/diet is known
        compatible_dishes = []
        for d in dishes:
            if effective_diet and not is_diet_compatible(effective_diet, d):
                continue
            conflict, _ = has_allergen_conflict(user_allergens, d)
            if conflict:
                continue
            compatible_dishes.append(d)

        if (effective_diet or user_allergens) and not compatible_dishes:
            continue

        prep_pool = compatible_dishes or dishes
        min_prep = min((d["prep_minutes"] for d in prep_pool), default=15)
        eta = calculate_eta_minutes(rest, delivery_coords, prep_minutes=min_prep)

        if max_eta is not None and eta > max_eta:
            continue

        results.append(
            {
                **rest,
                "estimated_eta_minutes": eta,
                "matching_dish_count": len(compatible_dishes) if compatible_dishes else len(dishes),
            }
        )
        if len(results) >= limit:
            break

    return results
