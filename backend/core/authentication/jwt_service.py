"""Reusable password hashing and JWT authentication utilities for REST and MCP."""

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from django.conf import settings
from pymongo.database import Database

from core.exceptions.errors import AuthenticationError
from core.repositories.user_repo import UserRepository


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(
    user_id: str,
    email: str,
    is_eval: bool = False,
    expires_minutes: int | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    ttl = expires_minutes if expires_minutes is not None else settings.JWT_EXPIRY_MINUTES
    payload = {
        "sub": user_id,
        "email": email,
        "is_eval": is_eval,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl)).timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    if not token:
        raise AuthenticationError("Missing authentication token.")
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if not payload.get("sub"):
            raise AuthenticationError("Token missing subject claim.")
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Authentication token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token.") from exc


def authenticate_bearer_token(
    auth_header: str | None,
    db: Database | None = None,
) -> dict[str, Any]:
    """Validate Authorization: Bearer <token> and return the authenticated user document."""
    if not auth_header or not isinstance(auth_header, str):
        raise AuthenticationError("Authorization header is required.")
    parts = auth_header.strip().split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthenticationError("Authorization header must be in 'Bearer <token>' format.")

    payload = decode_access_token(parts[1])
    user = UserRepository(db).find_by_id(payload["sub"])
    if not user:
        raise AuthenticationError("Authenticated user no longer exists.")
    return user
