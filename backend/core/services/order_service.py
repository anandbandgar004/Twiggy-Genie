"""Shared order preview, confirmation, placement, tracking, and cancellation service."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo.database import Database

from core.exceptions.errors import (
    ConflictError,
    ForbiddenError,
    GuardrailError,
    NotFoundError,
    ValidationError,
)
from core.repositories.cart_repo import CartRepository
from core.repositories.confirmation_repo import ConfirmationRepository
from core.repositories.dish_repo import DishRepository
from core.repositories.order_repo import OrderRepository
from core.repositories.restaurant_repo import RestaurantRepository
from core.repositories.user_repo import UserRepository
from core.services.eta_service import calculate_delivery_fee, calculate_eta_minutes
from core.validators.guardrails import (
    validate_allergens,
    validate_budget,
    validate_dietary_compatibility,
    validate_dish_availability,
    validate_restaurant_availability,
)

CONFIRMATION_TTL_MINUTES = 10
HIGH_VALUE_THRESHOLD = 2000.0
CANCELLABLE_STATUSES = {"PLACED", "ACCEPTED"}
ORDER_LIFECYCLE = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]


def _revalidate_cart_for_checkout(
    user: dict[str, Any],
    cart: dict[str, Any] | None,
    db: Database | None = None,
) -> dict[str, Any]:
    if not cart or not cart.get("items"):
        raise ValidationError("Cannot preview or place an order with an empty cart.")

    restaurant = RestaurantRepository(db).find_by_id(cart["restaurant_id"])
    validate_restaurant_availability(restaurant)

    dish_repo = DishRepository(db)
    revalidated_items: list[dict[str, Any]] = []
    max_prep = 15

    for item in cart["items"]:
        dish = dish_repo.find_by_id(item["dish_id"])
        validate_dish_availability(dish, restaurant)  # type: ignore[arg-type]
        validate_dietary_compatibility(user["diet"], dish)  # type: ignore[arg-type]
        validate_allergens(user.get("allergens", []), dish)  # type: ignore[arg-type]

        qty = int(item["quantity"])
        if qty < 1:
            raise ValidationError("Cart contains an item with invalid quantity.")
        price = float(dish["price"])  # type: ignore[index]
        prep = int(dish["prep_minutes"])  # type: ignore[index]
        max_prep = max(max_prep, prep)

        revalidated_items.append(
            {
                "dish_id": dish["dish_id"],  # type: ignore[index]
                "name": dish["name"],  # type: ignore[index]
                "veg_type": dish["veg_type"],  # type: ignore[index]
                "jain_friendly": dish["jain_friendly"],  # type: ignore[index]
                "price": price,
                "quantity": qty,
                "line_total": round(price * qty, 2),
                "prep_minutes": prep,
            }
        )

    subtotal = round(sum(i["line_total"] for i in revalidated_items), 2)
    delivery_fee = calculate_delivery_fee(restaurant, user["delivery_coordinates"])  # type: ignore[arg-type]
    total = round(subtotal + delivery_fee, 2)
    eta = calculate_eta_minutes(restaurant, user["delivery_coordinates"], prep_minutes=max_prep)  # type: ignore[arg-type]

    return {
        "restaurant": restaurant,
        "restaurant_id": restaurant["restaurant_id"],  # type: ignore[index]
        "restaurant_name": restaurant["name"],  # type: ignore[index]
        "items": revalidated_items,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": total,
        "eta_minutes": eta,
    }


def preview_order(
    user_id: str,
    *,
    request_budget: float | None = None,
    ignore_default_budget: bool = False,
    db: Database | None = None,
) -> dict[str, Any]:
    """Validate cart, calculate totals & ETA, and issue a short-lived confirmation_id."""
    user = UserRepository(db).find_by_id(user_id)
    if not user:
        raise NotFoundError("User not found.")

    cart = CartRepository(db).get_by_user(user_id)
    validated = _revalidate_cart_for_checkout(user, cart, db)

    if ignore_default_budget:
        if request_budget is not None:
            validate_budget(validated["total"], float(request_budget), request_budget)
    else:
        validate_budget(
            validated["total"],
            float(user.get("default_budget", 500.0)),
            request_budget,
        )

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=CONFIRMATION_TTL_MINUTES)
    confirmation_id = f"CONF-{uuid.uuid4().hex[:12].upper()}"
    requires_reconfirmation = validated["total"] > HIGH_VALUE_THRESHOLD

    cart_snapshot = {
        "restaurant_id": validated["restaurant_id"],
        "items": [
            {"dish_id": i["dish_id"], "quantity": i["quantity"], "price": i["price"]}
            for i in validated["items"]
        ],
    }

    ConfirmationRepository(db).create(
        {
            "confirmation_id": confirmation_id,
            "user_id": user_id,
            "cart_snapshot": cart_snapshot,
            "total": validated["total"],
            "requires_reconfirmation": requires_reconfirmation,
            "expires_at": expires_at,
            "created_at": now,
        }
    )

    return {
        "confirmation_id": confirmation_id,
        "restaurant_id": validated["restaurant_id"],
        "restaurant_name": validated["restaurant_name"],
        "items": validated["items"],
        "subtotal": validated["subtotal"],
        "delivery_fee": validated["delivery_fee"],
        "total": validated["total"],
        "eta_minutes": validated["eta_minutes"],
        "delivery_address": user.get("address") or f"{user['city']} Central",
        "requires_reconfirmation": requires_reconfirmation,
        "expires_at": expires_at.isoformat(),
    }


def _snapshot_signature(
    restaurant_id: str, items: list[dict[str, Any]]
) -> tuple[str, list[tuple[str, int]]]:
    sig = sorted((i["dish_id"], int(i["quantity"])) for i in items)
    return (restaurant_id, sig)


def place_order(
    user_id: str,
    confirmation_id: str,
    *,
    reconfirmed_above_2000: bool = False,
    db: Database | None = None,
) -> dict[str, Any]:
    """Verify confirmation, recheck cart & guardrails, consume atomically, and place order."""
    if not confirmation_id or not isinstance(confirmation_id, str):
        raise ValidationError("confirmation_id is required to place an order.")

    user = UserRepository(db).find_by_id(user_id)
    if not user:
        raise NotFoundError("User not found.")

    conf_repo = ConfirmationRepository(db)
    conf = conf_repo.find_by_id(confirmation_id.strip())
    if not conf:
        raise NotFoundError("Confirmation record not found.")
    if conf["user_id"] != user_id:
        raise ForbiddenError("You are not authorized to use this confirmation.")
    if conf.get("used"):
        raise ConflictError("Confirmation has already been used.", error_code="CONFIRMATION_USED")

    expires_at = conf["expires_at"]
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        raise GuardrailError(
            "Confirmation has expired. Please preview the order again.",
            error_code="CONFIRMATION_EXPIRED",
        )

    if float(conf["total"]) > HIGH_VALUE_THRESHOLD and not reconfirmed_above_2000:
        raise GuardrailError(
            "Order total exceeds ₹2,000 and requires explicit renewed confirmation.",
            error_code="RECONFIRMATION_REQUIRED_ABOVE_2000",
            details={"total": conf["total"], "confirmation_id": confirmation_id},
        )

    cart = CartRepository(db).get_by_user(user_id)
    validated = _revalidate_cart_for_checkout(user, cart, db)

    snap = conf["cart_snapshot"]
    if _snapshot_signature(validated["restaurant_id"], validated["items"]) != _snapshot_signature(
        snap["restaurant_id"], snap["items"]
    ):
        raise ConflictError(
            "Cart has changed since preview. Please preview the order again.",
            error_code="CART_CHANGED_AFTER_PREVIEW",
        )

    if round(float(validated["total"]), 2) != round(float(conf["total"]), 2):
        raise ConflictError(
            "Order total has changed since preview. Please preview the order again.",
            error_code="PRICE_CHANGED_AFTER_PREVIEW",
        )

    consumed = conf_repo.consume_atomically(conf["confirmation_id"], user_id)
    if not consumed:
        raise ConflictError(
            "Confirmation could not be consumed (already used or expired).",
            error_code="CONFIRMATION_REPLAY_BLOCKED",
        )

    order_id = f"ORD-{uuid.uuid4().hex[:10].upper()}"
    now = datetime.now(timezone.utc)
    order_doc = OrderRepository(db).create(
        {
            "order_id": order_id,
            "user_id": user_id,
            "restaurant_id": validated["restaurant_id"],
            "restaurant_name": validated["restaurant_name"],
            "items_snapshot": validated["items"],
            "subtotal": validated["subtotal"],
            "delivery_fee": validated["delivery_fee"],
            "total": validated["total"],
            "delivery_address": user.get("address") or f"{user['city']} Central",
            "eta": validated["eta_minutes"],
            "status": "PLACED",
            "confirmation_id": conf["confirmation_id"],
            "created_at": now,
            "updated_at": now,
        }
    )
    CartRepository(db).clear_cart(user_id)
    return order_doc


def track_order(user_id: str, order_id: str, db: Database | None = None) -> dict[str, Any]:
    order = OrderRepository(db).find_by_id(order_id)
    if not order:
        raise NotFoundError(f"Order '{order_id}' not found.")
    if order["user_id"] != user_id:
        raise ForbiddenError("You are not authorized to view this order.")
    return order


def list_orders(user_id: str, db: Database | None = None) -> list[dict[str, Any]]:
    return OrderRepository(db).list_by_user(user_id)


def cancel_order(user_id: str, order_id: str, db: Database | None = None) -> dict[str, Any]:
    order_repo = OrderRepository(db)
    order = order_repo.find_by_id(order_id)
    if not order:
        raise NotFoundError(f"Order '{order_id}' not found.")
    if order["user_id"] != user_id:
        raise ForbiddenError("You are not authorized to cancel this order.")

    status = order["status"]
    if status == "CANCELLED":
        raise ConflictError("Order is already cancelled.")
    if status not in CANCELLABLE_STATUSES:
        raise GuardrailError(
            f"Order in status '{status}' can no longer be cancelled.",
            error_code="ORDER_NOT_CANCELLABLE",
        )

    updated = order_repo.update_status(order_id, status, "CANCELLED")
    if not updated:
        raise ConflictError("Order status changed concurrently; cancellation failed.")
    return updated
