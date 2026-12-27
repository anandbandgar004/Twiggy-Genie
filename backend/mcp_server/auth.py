"""Bearer-token authentication middleware and request context for the MCP server."""

from contextvars import ContextVar
from typing import Any

from core.authentication.jwt_service import authenticate_bearer_token
from core.exceptions.errors import AuthenticationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

_current_user_var: ContextVar[dict[str, Any] | None] = ContextVar("mcp_current_user", default=None)


def get_current_mcp_user() -> dict[str, Any]:
    """Return the authenticated user for the active MCP request."""
    user = _current_user_var.get()
    if not user:
        raise AuthenticationError("Unauthenticated MCP request.")
    return user


class BearerAuthMiddleware(BaseHTTPMiddleware):
    """Authenticate every /mcp request using the shared JWT Bearer service."""

    async def dispatch(self, request: Request, call_next):
        if request.url.path == "/health" or request.url.path.startswith("/.well-known/"):
            return await call_next(request)

        auth_header = request.headers.get("authorization")
        try:
            user = authenticate_bearer_token(auth_header)
        except AuthenticationError as exc:
            return JSONResponse(
                {"error": exc.message, "code": exc.error_code},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = _current_user_var.set(user)
        try:
            return await call_next(request)
        finally:
            _current_user_var.reset(token)
