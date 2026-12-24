"""Typed Pydantic schemas for Twiggy Genie MCP tools."""

from typing import Any

from pydantic import BaseModel, Field


class RestaurantSummary(BaseModel):
    restaurant_id: str
    name: str
    city: str
    cuisine: str
    description: str
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
    estimated_eta_minutes: int
    matching_dish_count: int


class SearchRestaurantsResult(BaseModel):
    restaurants: list[RestaurantSummary]
    count: int


class DishSummary(BaseModel):
    dish_id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: float
    prep_minutes: int
    rating: float


class GetMenuResult(BaseModel):
    restaurant_id: str
    restaurant_name: str
    is_open: bool
    dishes: list[DishSummary]
    total_dishes: int


class CartItemSummary(BaseModel):
    dish_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    price: float
    quantity: int
    line_total: float


class CartResult(BaseModel):
    user_id: str
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    items: list[CartItemSummary] = Field(default_factory=list)
    subtotal: float
    delivery_fee: float
    total: float
    eta_minutes: int | None = None


class PreviewOrderResult(BaseModel):
    confirmation_id: str
    restaurant_id: str
    restaurant_name: str
    items: list[CartItemSummary]
    subtotal: float
    delivery_fee: float
    total: float
    eta_minutes: int
    delivery_address: str
    requires_reconfirmation: bool
    expires_at: str


class OrderResult(BaseModel):
    order_id: str
    user_id: str
    restaurant_id: str
    restaurant_name: str | None = None
    items_snapshot: list[dict[str, Any]]
    subtotal: float
    delivery_fee: float
    total: float
    delivery_address: str
    eta: int
    status: str
