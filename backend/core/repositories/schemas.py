"""Pydantic document schemas for MongoDB collections and dataset import validation."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class Coordinates(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)


class UserDocument(BaseModel):
    name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)
    password_hash: str
    city: str = Field(..., min_length=1)
    address: str = ""
    delivery_coordinates: Coordinates
    diet: Literal["veg", "nonveg", "Jain", "eggetarian"] = "veg"
    allergens: list[str] = Field(default_factory=list)
    default_budget: float = Field(default=500.0, gt=0)
    is_eval: bool = False
    created_at: datetime
    updated_at: datetime


class RestaurantImportSchema(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    city: str = Field(..., min_length=1)
    cuisine: str = Field(..., min_length=1)
    description: str = ""
    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)
    rating: float = Field(..., ge=0.0, le=5.0)
    open_hours: str = Field(..., min_length=1)
    is_open: bool
    price_band: int = Field(..., ge=1, le=4)

    def to_mongo_doc(self) -> dict[str, Any]:
        return {
            "restaurant_id": self.id,
            "name": self.name,
            "city": self.city,
            "cuisine": self.cuisine,
            "description": self.description,
            "lat": self.lat,
            "lng": self.lng,
            "rating": self.rating,
            "open_hours": self.open_hours,
            "is_open": self.is_open,
            "price_band": self.price_band,
        }


class DishImportSchema(BaseModel):
    id: str = Field(..., min_length=1)
    restaurant_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    veg_type: Literal["veg", "egg", "nonveg"]
    jain_friendly: bool
    spice_level: int = Field(..., ge=0, le=5)
    allergens: list[str] = Field(default_factory=list)
    price: float = Field(..., gt=0)
    prep_minutes: int = Field(..., ge=1)
    rating: float = Field(..., ge=0.0, le=5.0)

    @field_validator("allergens", mode="before")
    @classmethod
    def ensure_allergen_list(cls, v: Any) -> list[str]:
        if v is None:
            raise ValueError("allergens must be a list, not null")
        if not isinstance(v, list):
            raise ValueError("allergens must be a list")
        return [str(item).strip().lower() for item in v if str(item).strip()]

    def to_mongo_doc(self) -> dict[str, Any]:
        return {
            "dish_id": self.id,
            "restaurant_id": self.restaurant_id,
            "name": self.name,
            "veg_type": self.veg_type,
            "jain_friendly": self.jain_friendly,
            "spice_level": self.spice_level,
            "allergens": self.allergens,
            "price": self.price,
            "prep_minutes": self.prep_minutes,
            "rating": self.rating,
        }
