"""Haversine ETA and delivery fee calculation service."""

from typing import Any

from core.utils.geo import haversine_km

AVERAGE_SPEED_KMH = 25.0
MIN_TRAVEL_MINUTES = 5


def calculate_distance_km(
    restaurant: dict[str, Any],
    delivery_coordinates: dict[str, float],
) -> float:
    return haversine_km(
        float(restaurant["lat"]),
        float(restaurant["lng"]),
        float(delivery_coordinates["lat"]),
        float(delivery_coordinates["lng"]),
    )


def calculate_eta_minutes(
    restaurant: dict[str, Any],
    delivery_coordinates: dict[str, float],
    prep_minutes: int = 15,
) -> int:
    """ETA = max(prep_minutes) + travel_time, where travel_time = distance / 25 km/h * 60."""
    distance_km = calculate_distance_km(restaurant, delivery_coordinates)
    travel_minutes = max(MIN_TRAVEL_MINUTES, round((distance_km / AVERAGE_SPEED_KMH) * 60))
    return int(prep_minutes) + travel_minutes


def calculate_delivery_fee(
    restaurant: dict[str, Any],
    delivery_coordinates: dict[str, float],
) -> float:
    """Deterministic delivery fee: ₹20 base + ₹5/km, capped between ₹20 and ₹60."""
    distance_km = calculate_distance_km(restaurant, delivery_coordinates)
    fee = round(20.0 + distance_km * 5.0, 2)
    return float(min(60.0, max(20.0, fee)))
