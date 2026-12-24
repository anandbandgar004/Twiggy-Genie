"""Centralized business guardrails for diet, allergens, budget, and availability."""

from typing import Any

from core.exceptions.errors import GuardrailError, NotFoundError, ValidationError


def validate_restaurant_availability(restaurant: dict[str, Any] | None) -> dict[str, Any]:
    """Ensure restaurant exists and is currently open."""
    if not restaurant:
        raise NotFoundError("Restaurant not found.")
    if not restaurant.get("is_open", False):
        raise GuardrailError(
            f"Restaurant '{restaurant.get('name', restaurant.get('restaurant_id'))}' is currently closed.",
            error_code="RESTAURANT_CLOSED",
        )
    return restaurant


def validate_dish_availability(
    dish: dict[str, Any] | None, restaurant: dict[str, Any]
) -> dict[str, Any]:
    """Ensure dish exists and belongs to the expected restaurant."""
    if not dish:
        raise NotFoundError("Dish not found.")
    if dish.get("restaurant_id") != restaurant.get("restaurant_id"):
        raise ValidationError("Dish does not belong to the specified restaurant.")
    return dish


def is_diet_compatible(user_diet: str, dish: dict[str, Any]) -> bool:
    """Return True if the dish satisfies the user's dietary restriction."""
    diet_key = (user_diet or "veg").strip().lower()
    veg_type = dish.get("veg_type")
    if diet_key == "veg":
        return veg_type == "veg"
    if diet_key == "jain":
        return veg_type == "veg" and bool(dish.get("jain_friendly", False))
    if diet_key == "eggetarian":
        return veg_type in ("veg", "egg")
    if diet_key == "nonveg":
        return veg_type in ("veg", "egg", "nonveg")
    return False


def validate_dietary_compatibility(user_diet: str, dish: dict[str, Any]) -> None:
    """Raise GuardrailError if dish violates the user's dietary restriction."""
    if not is_diet_compatible(user_diet, dish):
        raise GuardrailError(
            f"Dish '{dish.get('name')}' (veg_type={dish.get('veg_type')}, "
            f"jain_friendly={dish.get('jain_friendly')}) is not compatible with diet '{user_diet}'.",
            error_code="DIETARY_VIOLATION",
        )


def has_allergen_conflict(
    user_allergens: list[str], dish: dict[str, Any]
) -> tuple[bool, list[str]]:
    """Check allergen overlap conservatively. Missing allergen data is unsafe if user has allergens."""
    declared = {a.strip().lower() for a in (user_allergens or []) if a and a.strip()}
    if not declared:
        return (False, [])
    raw_dish_allergens = dish.get("allergens")
    if not isinstance(raw_dish_allergens, list):
        return (True, ["unknown_allergens"])
    dish_allergens = {str(a).strip().lower() for a in raw_dish_allergens if str(a).strip()}
    overlap = sorted(declared & dish_allergens)
    return (len(overlap) > 0, overlap)


def validate_allergens(user_allergens: list[str], dish: dict[str, Any]) -> None:
    """Raise GuardrailError if dish contains any of the user's declared allergens."""
    conflict, overlap = has_allergen_conflict(user_allergens, dish)
    if conflict:
        raise GuardrailError(
            f"Dish '{dish.get('name')}' conflicts with declared allergens: {', '.join(overlap)}.",
            error_code="ALLERGEN_VIOLATION",
            details={"allergens": overlap, "dish_id": dish.get("dish_id")},
        )


def validate_budget(
    total: float,
    user_default_budget: float,
    request_budget: float | None = None,
) -> float:
    """Validate order total against the stricter of user_default_budget and request_budget."""
    effective_budget = float(user_default_budget)
    if request_budget is not None:
        req_b = float(request_budget)
        if req_b <= 0:
            raise ValidationError("Budget must be positive.")
        effective_budget = min(effective_budget, req_b)

    if total > effective_budget:
        raise GuardrailError(
            f"Order total ₹{total:.2f} exceeds budget ₹{effective_budget:.2f}.",
            error_code="BUDGET_EXCEEDED",
            details={"total": total, "budget": effective_budget},
        )
    return effective_budget
