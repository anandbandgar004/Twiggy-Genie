"""Remote Streamable HTTP MCP Server for Twiggy Genie."""

import os
import sys
from pathlib import Path

import django
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.responses import JSONResponse
from starlette.routing import Route

# Ensure Django settings are initialized before importing shared core services
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from mcp_server.auth import BearerAuthMiddleware  # noqa: E402
from mcp_server.tools.commerce_tools import register_tools  # noqa: E402


def _parse_csv_env(name: str, default: str) -> list[str]:
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def create_mcp_server() -> FastMCP:
    enable_rebinding = (
        os.environ.get("MCP_ENABLE_DNS_REBINDING_PROTECTION", "True").lower()
        in ("true", "1", "yes")
    )
    allowed_hosts = _parse_csv_env(
        "MCP_ALLOWED_HOSTS",
        "127.0.0.1:*,localhost:*,mcp:*",
    )
    render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
    if render_host and render_host not in allowed_hosts:
        allowed_hosts.append(render_host)

    allowed_origins = _parse_csv_env(
        "MCP_ALLOWED_ORIGINS",
        "http://127.0.0.1:*,http://localhost:*,https://*",
    )

    mcp = FastMCP(
        name="twiggy-genie-mcp",
        instructions=(
            "Twiggy Genie food-ordering MCP server. All tools enforce authenticated "
            "user dietary, allergen, budget, and confirmation rules server-side."
        ),
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=enable_rebinding,
            allowed_hosts=allowed_hosts,
            allowed_origins=allowed_origins,
        ),
    )
    register_tools(mcp)
    return mcp


def create_asgi_app():
    mcp = create_mcp_server()
    app = mcp.streamable_http_app()

    async def health(request):
        return JSONResponse({"status": "ok", "service": "twiggy-genie-mcp", "endpoint": "/mcp"})

    app.routes.insert(0, Route("/health", health, methods=["GET"]))
    app.add_middleware(BearerAuthMiddleware)
    return app


app = create_asgi_app()

if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("MCP_PORT", "8001"))
    uvicorn.run(app, host="0.0.0.0", port=port)
