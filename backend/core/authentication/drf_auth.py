"""DRF authentication backend using shared Bearer JWT verification."""

from dataclasses import dataclass
from typing import Any

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from core.authentication.jwt_service import authenticate_bearer_token
from core.exceptions.errors import AuthenticationError


@dataclass
class AuthenticatedUser:
    """Lightweight authenticated principal attached to DRF request.user."""

    id: str
    email: str
    name: str
    city: str
    address: str
    delivery_coordinates: dict[str, float]
    diet: str
    allergens: list[str]
    default_budget: float
    is_eval: bool
    raw: dict[str, Any]

    @property
    def is_authenticated(self) -> bool:
        return True

    @classmethod
    def from_doc(cls, doc: dict[str, Any]) -> "AuthenticatedUser":
        return cls(
            id=doc["id"],
            email=doc["email"],
            name=doc["name"],
            city=doc["city"],
            address=doc.get("address", ""),
            delivery_coordinates=doc["delivery_coordinates"],
            diet=doc["diet"],
            allergens=list(doc.get("allergens", [])),
            default_budget=float(doc.get("default_budget", 500.0)),
            is_eval=bool(doc.get("is_eval", False)),
            raw=doc,
        )


class BearerJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.META.get("HTTP_AUTHORIZATION")
        if not auth_header:
            return None
        try:
            user_doc = authenticate_bearer_token(auth_header)
        except AuthenticationError as exc:
            raise AuthenticationFailed(exc.message) from exc
        return (AuthenticatedUser.from_doc(user_doc), None)

    def authenticate_header(self, request):
        return "Bearer"
