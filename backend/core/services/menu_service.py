"""Shared menu retrieval service."""

from typing import Any

from pymongo.database import Database

from core.exceptions.errors import NotFoundError, ValidationError
from core.repositories.dish_repo import DishRepository
from core.repositories.restaurant_repo import RestaurantRepository
from core.repositories.user_repo import UserRepository
from core.validators.guardrails import has_allergen_conflict, is_diet_compatible


def get_menu(
    restaurant_id: str,
    user_id: str | None = None,
    *,
    diet: str | None = None,
    jain_only: bool | None = None,
    exclude_allergens: list[str] | None = None,
    max_price: float | None = None,
    max_spice: int | None = None,
    min_rating: float | None = None,
    enforce_user_safety: bool = True,
    db: Database | None = None,
) -> dict[str, Any]:
    """Retrieve a restaurant's menu with dietary, allergen, spice, price, and rating filters."""
    if max_price is not None and max_price <= 0:
        raise ValidationError("max_price must be positive.")
    if max_spice is not None and (max_spice < 0 or max_spice > 5):
        raise ValidationError("max_spice must be between 0 and 5.")
    if min_rating is not None and (min_rating < 0 or min_rating > 5):
        raise ValidationError("min_rating must be between 0 and 5.")

    restaurant = RestaurantRepository(db).find_by_id(restaurant_id)
    if not restaurant:
        raise NotFoundError(f"Restaurant '{restaurant_id}' not found.")

    user = UserRepository(db).find_by_id(user_id) if user_id else None
    effective_diet = diet or (user["diet"] if (user and enforce_user_safety) else None)

    combined_allergens: list[str] = []
    if user and enforce_user_safety:
        combined_allergens.extend(user.get("allergens", []))
    if exclude_allergens:
        combined_allergens.extend(exclude_allergens)

    dishes = DishRepository(db).find_by_restaurant(restaurant_id)
    filtered: list[dict[str, Any]] = []
    for dish in dishes:
        if effective_diet and not is_diet_compatible(effective_diet, dish):
            continue
        if jain_only is True and not (dish["veg_type"] == "veg" and dish.get("jain_friendly")):
            continue
        if combined_allergens:
            conflict, _ = has_allergen_conflict(combined_allergens, dish)
            if conflict:
                continue
        if max_price is not None and dish["price"] > max_price:
            continue
        if max_spice is not None and dish["spice_level"] > max_spice:
            continue
        if min_rating is not None and dish["rating"] < min_rating:
            continue
        filtered.append(dish)

    return {
        "restaurant": restaurant,
        "dishes": filtered,
        "total_dishes": len(filtered),
    }
