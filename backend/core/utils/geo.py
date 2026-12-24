"""Geographic utilities and deterministic city centroids for Twiggy Genie."""

import math

CITY_CENTROIDS: dict[str, dict[str, float]] = {
    "Bengaluru": {"lat": 12.96801, "lng": 77.58710},
    "Chennai": {"lat": 13.06893, "lng": 80.27467},
    "Delhi": {"lat": 28.62248, "lng": 77.21457},
    "Hyderabad": {"lat": 17.38923, "lng": 78.48036},
    "Mumbai": {"lat": 19.05897, "lng": 72.87822},
    "Pune": {"lat": 18.51159, "lng": 73.87447},
}

_CITY_LOOKUP = {k.lower(): k for k in CITY_CENTROIDS}


def normalize_city(city: str) -> str:
    """Return canonical city name if known, else stripped city string."""
    cleaned = city.strip()
    return _CITY_LOOKUP.get(cleaned.lower(), cleaned)


def get_city_coordinates(city: str) -> dict[str, float]:
    """Return deterministic city-level coordinates for a city."""
    canonical = normalize_city(city)
    if canonical in CITY_CENTROIDS:
        return dict(CITY_CENTROIDS[canonical])
    # Fallback to Bengaluru centroid if an unknown city is supplied
    return dict(CITY_CENTROIDS["Bengaluru"])


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))
