"""Shared cart management service enforcing single-restaurant and safety rules."""

from typing import Any

from pymongo.database import Database

from core.exceptions.errors import ConflictError, NotFoundError, ValidationError
from core.repositories.cart_repo import CartRepository
from core.repositories.dish_repo import DishRepository
from core.repositories.restaurant_repo import RestaurantRepository
from core.repositories.user_repo import UserRepository
from core.services.eta_service import calculate_delivery_fee, calculate_eta_minutes
from core.validators.guardrails import (
    validate_allergens,
    validate_dietary_compatibility,
    validate_dish_availability,
    validate_restaurant_availability,
)


def _empty_cart(user_id: str) -> dict[str, Any]:
    return {
        "user_id": user_id,
        "restaurant_id": None,
        "restaurant_name": None,
        "items": [],
        "subtotal": 0.0,
        "delivery_fee": 0.0,
        "total": 0.0,
        "eta_minutes": None,
    }


def _enrich_cart(
    cart: dict[str, Any] | None,
    user: dict[str, Any],
    db: Database | None = None,
) -> dict[str, Any]:
    if not cart or not cart.get("items"):
        return _empty_cart(user["id"])

    restaurant = RestaurantRepository(db).find_by_id(cart["restaurant_id"])
    items = cart["items"]
    subtotal = round(sum(float(i["price"]) * int(i["quantity"]) for i in items), 2)
    if restaurant:
        max_prep = max((int(i.get("prep_minutes", 15)) for i in items), default=15)
        delivery_fee = calculate_delivery_fee(restaurant, user["delivery_coordinates"])
        eta = calculate_eta_minutes(restaurant, user["delivery_coordinates"], prep_minutes=max_prep)
        rest_name = restaurant["name"]
    else:
        delivery_fee = 0.0
        eta = None
        rest_name = None

    return {
        "user_id": user["id"],
        "restaurant_id": cart["restaurant_id"],
        "restaurant_name": rest_name,
        "items": items,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": round(subtotal + delivery_fee, 2),
        "eta_minutes": eta,
        "updated_at": cart.get("updated_at"),
    }


def get_cart(user_id: str, db: Database | None = None) -> dict[str, Any]:
    user = UserRepository(db).find_by_id(user_id)
    if not user:
        raise NotFoundError("User not found.")
    cart = CartRepository(db).get_by_user(user_id)
    return _enrich_cart(cart, user, db)


def add_to_cart(
    user_id: str,
    dish_id: str,
    quantity: int = 1,
    replace_restaurant: bool = False,
    set_quantity: bool = False,
    db: Database | None = None,
) -> dict[str, Any]:
    if not isinstance(quantity, int) or isinstance(quantity, bool):
        raise ValidationError("quantity must be an integer.")
    if set_quantity and quantity == 0:
        return remove_cart_item(user_id, dish_id, db=db)
    if quantity < 1:
        raise ValidationError("quantity must be a positive integer.")

    user = UserRepository(db).find_by_id(user_id)
    if not user:
        raise NotFoundError("User not found.")

    dish = DishRepository(db).find_by_id(dish_id)
    if not dish:
        raise NotFoundError(f"Dish '{dish_id}' not found.")

    restaurant = RestaurantRepository(db).find_by_id(dish["restaurant_id"])
    validate_restaurant_availability(restaurant)
    validate_dish_availability(dish, restaurant)  # type: ignore[arg-type]
    validate_dietary_compatibility(user["diet"], dish)
    validate_allergens(user.get("allergens", []), dish)

    cart_repo = CartRepository(db)
    existing = cart_repo.get_by_user(user_id)

    if (
        existing
        and existing.get("items")
        and existing.get("restaurant_id") != restaurant["restaurant_id"]  # type: ignore[index]
    ):
        if not replace_restaurant:
            raise ConflictError(
                "Cart already contains items from another restaurant "
                f"({existing.get('restaurant_id')}). Clear cart or confirm replacement.",
                error_code="CROSS_RESTAURANT_CART",
            )
        items: list[dict[str, Any]] = []
    else:
        items = list(existing.get("items", [])) if existing else []

    updated = False
    for item in items:
        if item["dish_id"] == dish["dish_id"]:
            item["quantity"] = quantity if set_quantity else int(item["quantity"]) + quantity
            item["price"] = float(dish["price"])
            item["line_total"] = round(item["price"] * item["quantity"], 2)
            updated = True
            break

    if not updated:
        items.append(
            {
                "dish_id": dish["dish_id"],
                "name": dish["name"],
                "veg_type": dish["veg_type"],
                "jain_friendly": dish["jain_friendly"],
                "allergens": dish["allergens"],
                "prep_minutes": dish["prep_minutes"],
                "price": float(dish["price"]),
                "quantity": quantity,
                "line_total": round(float(dish["price"]) * quantity, 2),
            }
        )

    subtotal = round(sum(float(i["price"]) * int(i["quantity"]) for i in items), 2)
    saved = cart_repo.upsert_cart(user_id, restaurant["restaurant_id"], items, subtotal)  # type: ignore[index]
    return _enrich_cart(saved, user, db)


def update_cart_item(
    user_id: str,
    dish_id: str,
    quantity: int,
    db: Database | None = None,
) -> dict[str, Any]:
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 0:
        raise ValidationError("quantity must be a non-negative integer.")

    user = UserRepository(db).find_by_id(user_id)
    if not user:
        raise NotFoundError("User not found.")

    cart_repo = CartRepository(db)
    existing = cart_repo.get_by_user(user_id)
    if not existing or not existing.get("items"):
        raise NotFoundError("Cart is empty.")

    if quantity == 0:
        return remove_cart_item(user_id, dish_id, db=db)

    dish = DishRepository(db).find_by_id(dish_id)
    if not dish:
        raise NotFoundError(f"Dish '{dish_id}' not found.")
    restaurant = RestaurantRepository(db).find_by_id(dish["restaurant_id"])
    validate_restaurant_availability(restaurant)
    validate_dietary_compatibility(user["diet"], dish)
    validate_allergens(user.get("allergens", []), dish)

    items = list(existing["items"])
    found = False
    for item in items:
        if item["dish_id"] == dish_id:
            item["quantity"] = quantity
            item["price"] = float(dish["price"])
            item["line_total"] = round(item["price"] * quantity, 2)
            found = True
            break

    if not found:
        raise NotFoundError(f"Dish '{dish_id}' is not in your cart.")

    subtotal = round(sum(float(i["price"]) * int(i["quantity"]) for i in items), 2)
    saved = cart_repo.upsert_cart(user_id, existing["restaurant_id"], items, subtotal)
    return _enrich_cart(saved, user, db)


def remove_cart_item(
    user_id: str,
    dish_id: str,
    db: Database | None = None,
) -> dict[str, Any]:
    user = UserRepository(db).find_by_id(user_id)
    if not user:
        raise NotFoundError("User not found.")

    cart_repo = CartRepository(db)
    existing = cart_repo.get_by_user(user_id)
    if not existing or not existing.get("items"):
        return _empty_cart(user_id)

    items = [i for i in existing["items"] if i["dish_id"] != dish_id]
    if not items:
        cart_repo.clear_cart(user_id)
        return _empty_cart(user_id)

    subtotal = round(sum(float(i["price"]) * int(i["quantity"]) for i in items), 2)
    saved = cart_repo.upsert_cart(user_id, existing["restaurant_id"], items, subtotal)
    return _enrich_cart(saved, user, db)


def clear_cart(user_id: str, db: Database | None = None) -> dict[str, Any]:
    user = UserRepository(db).find_by_id(user_id)
    if not user:
        raise NotFoundError("User not found.")
    CartRepository(db).clear_cart(user_id)
    return _empty_cart(user_id)
