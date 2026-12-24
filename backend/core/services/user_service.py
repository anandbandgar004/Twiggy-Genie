"""Shared user registration, login, profile, and evaluation-token service."""

import uuid
from typing import Any

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from core.authentication.jwt_service import (
    create_access_token,
    hash_password,
    verify_password,
)
from core.exceptions.errors import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from core.repositories.user_repo import UserRepository
from core.utils.geo import get_city_coordinates, normalize_city

CANONICAL_DIETS: dict[str, str] = {
    "veg": "veg",
    "nonveg": "nonveg",
    "jain": "Jain",
    "eggetarian": "eggetarian",
}

SUPPORTED_ALLERGENS = {
    "dairy",
    "gluten",
    "soy",
    "peanut",
    "tree_nut",
    "egg",
    "shellfish",
}


def normalize_diet(diet: str) -> str:
    if not isinstance(diet, str):
        raise ValidationError("diet must be a string.")
    key = diet.strip().lower()
    if key not in CANONICAL_DIETS:
        raise ValidationError(
            f"Unsupported diet '{diet}'. Supported values: veg, nonveg, Jain, eggetarian."
        )
    return CANONICAL_DIETS[key]


def normalize_allergens(allergens: list[str] | None) -> list[str]:
    if allergens is None:
        return []
    if not isinstance(allergens, list):
        raise ValidationError("allergens must be a list of strings.")
    normalized: list[str] = []
    for item in allergens:
        val = str(item).strip().lower()
        if val and val not in normalized:
            normalized.append(val)
    return normalized


def sanitize_user_profile(user_doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": user_doc["id"],
        "name": user_doc["name"],
        "email": user_doc["email"],
        "city": user_doc["city"],
        "address": user_doc.get("address", ""),
        "delivery_coordinates": user_doc["delivery_coordinates"],
        "diet": user_doc["diet"],
        "allergens": list(user_doc.get("allergens", [])),
        "default_budget": float(user_doc.get("default_budget", 500.0)),
        "is_eval": bool(user_doc.get("is_eval", False)),
    }


def register_user(data: dict[str, Any], db: Database | None = None) -> dict[str, Any]:
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    city = normalize_city(str(data.get("city", "Bengaluru")))
    address = str(data.get("address", "")).strip()
    diet = normalize_diet(str(data.get("diet", "veg")))
    allergens = normalize_allergens(data.get("allergens", []))
    default_budget = float(data.get("default_budget", 500.0))

    if not name:
        raise ValidationError("name is required.")
    if not email or "@" not in email:
        raise ValidationError("A valid email is required.")
    if len(password) < 6:
        raise ValidationError("password must be at least 6 characters.")
    if default_budget <= 0:
        raise ValidationError("default_budget must be positive.")

    coords = data.get("delivery_coordinates") or get_city_coordinates(city)
    if not isinstance(coords, dict) or "lat" not in coords or "lng" not in coords:
        raise ValidationError("delivery_coordinates must include lat and lng.")

    repo = UserRepository(db)
    try:
        user = repo.create(
            {
                "name": name,
                "email": email,
                "password_hash": hash_password(password),
                "city": city,
                "address": address or f"{city} Central",
                "delivery_coordinates": {"lat": float(coords["lat"]), "lng": float(coords["lng"])},
                "diet": diet,
                "allergens": allergens,
                "default_budget": default_budget,
                "is_eval": False,
            }
        )
    except DuplicateKeyError as exc:
        raise ConflictError("An account with this email already exists.") from exc

    token = create_access_token(user["id"], user["email"], is_eval=False)
    return {"token": token, "user": sanitize_user_profile(user)}


def login_user(email: str, password: str, db: Database | None = None) -> dict[str, Any]:
    cleaned_email = str(email).strip().lower()
    if not cleaned_email or not password:
        raise ValidationError("email and password are required.")

    user = UserRepository(db).find_by_email(cleaned_email)
    if not user or not verify_password(password, user.get("password_hash", "")):
        raise AuthenticationError("Invalid email or password.")

    token = create_access_token(user["id"], user["email"], is_eval=bool(user.get("is_eval", False)))
    return {"token": token, "user": sanitize_user_profile(user)}


def get_profile(user_id: str, db: Database | None = None) -> dict[str, Any]:
    user = UserRepository(db).find_by_id(user_id)
    if not user:
        raise NotFoundError("User not found.")
    return sanitize_user_profile(user)


def update_profile(
    user_id: str, updates: dict[str, Any], db: Database | None = None
) -> dict[str, Any]:
    allowed_updates: dict[str, Any] = {}
    if "name" in updates:
        name = str(updates["name"]).strip()
        if not name:
            raise ValidationError("name cannot be empty.")
        allowed_updates["name"] = name
    if "city" in updates:
        city = normalize_city(str(updates["city"]))
        if not city:
            raise ValidationError("city cannot be empty.")
        allowed_updates["city"] = city
        if "delivery_coordinates" not in updates:
            allowed_updates["delivery_coordinates"] = get_city_coordinates(city)
    if "address" in updates:
        allowed_updates["address"] = str(updates["address"]).strip()
    if "delivery_coordinates" in updates:
        coords = updates["delivery_coordinates"]
        if not isinstance(coords, dict) or "lat" not in coords or "lng" not in coords:
            raise ValidationError("delivery_coordinates must include lat and lng.")
        allowed_updates["delivery_coordinates"] = {
            "lat": float(coords["lat"]),
            "lng": float(coords["lng"]),
        }
    if "diet" in updates:
        allowed_updates["diet"] = normalize_diet(updates["diet"])
    if "allergens" in updates:
        allowed_updates["allergens"] = normalize_allergens(updates["allergens"])
    if "default_budget" in updates:
        budget = float(updates["default_budget"])
        if budget <= 0:
            raise ValidationError("default_budget must be positive.")
        allowed_updates["default_budget"] = budget

    if not allowed_updates:
        return get_profile(user_id, db)

    updated = UserRepository(db).update_by_id(user_id, allowed_updates)
    if not updated:
        raise NotFoundError("User not found.")
    return sanitize_user_profile(updated)


def create_eval_user_and_token(data: dict[str, Any], db: Database | None = None) -> dict[str, Any]:
    diet = normalize_diet(str(data.get("diet", "veg")))
    allergens = normalize_allergens(data.get("allergens", []))
    city = normalize_city(str(data.get("city", "")))
    if not city:
        raise ValidationError("city is required.")
    budget_raw = data.get("budget", 500)
    budget = float(budget_raw)
    if budget <= 0:
        raise ValidationError("budget must be positive.")

    eval_uuid = uuid.uuid4().hex[:12]
    email = f"eval_{eval_uuid}@eval.twiggygenie.local"
    coords = get_city_coordinates(city)

    user = UserRepository(db).create(
        {
            "name": f"Eval User {eval_uuid}",
            "email": email,
            "password_hash": "",
            "city": city,
            "address": f"{city} Eval Delivery Zone",
            "delivery_coordinates": coords,
            "diet": diet,
            "allergens": allergens,
            "default_budget": budget,
            "is_eval": True,
        }
    )
    token = create_access_token(user["id"], user["email"], is_eval=True)
    return {"token": token, "user": sanitize_user_profile(user)}
