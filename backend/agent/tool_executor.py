"""Tool definitions and executors (remote MCP client or direct shared services)."""

import asyncio
import json
import time
from abc import ABC, abstractmethod
from typing import Any

import httpx
from core.exceptions.errors import DomainError
from core.services import (
    cart_service,
    menu_service,
    order_service,
    restaurant_service,
)
from django.conf import settings
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pymongo.database import Database

GENIE_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "name": "search_restaurants",
        "description": "Search open restaurants by city, cuisine, diet, min_rating, max_price_band, max_eta, or query.",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string"},
                "cuisine": {"type": "string"},
                "diet": {"type": "string"},
                "min_rating": {"type": "number"},
                "max_price_band": {"type": "integer"},
                "max_eta": {"type": "integer"},
                "query": {"type": "string"},
                "limit": {"type": "integer"},
            },
        },
    },
    {
        "name": "get_menu",
        "description": "Get a restaurant's menu filtered by user safety rules and optional price/spice/rating/diet filters.",
        "parameters": {
            "type": "object",
            "properties": {
                "restaurant_id": {"type": "string"},
                "diet": {"type": "string"},
                "jain_only": {"type": "boolean"},
                "exclude_allergens": {"type": "array", "items": {"type": "string"}},
                "max_price": {"type": "number"},
                "max_spice": {"type": "integer"},
                "min_rating": {"type": "number"},
            },
            "required": ["restaurant_id"],
        },
    },
    {
        "name": "add_to_cart",
        "description": "Add a dish to the user's cart after backend dietary, allergen, and availability validation.",
        "parameters": {
            "type": "object",
            "properties": {
                "dish_id": {"type": "string"},
                "quantity": {"type": "integer"},
                "replace_restaurant": {"type": "boolean"},
            },
            "required": ["dish_id"],
        },
    },
    {
        "name": "update_cart_item",
        "description": "Update the quantity of a dish already in the cart (quantity=0 removes it).",
        "parameters": {
            "type": "object",
            "properties": {
                "dish_id": {"type": "string"},
                "quantity": {"type": "integer"},
            },
            "required": ["dish_id", "quantity"],
        },
    },
    {
        "name": "view_cart",
        "description": "View the user's current cart, subtotal, delivery fee, total, and ETA.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "preview_order",
        "description": "Validate the cart and create a confirmation_id before placing an order.",
        "parameters": {
            "type": "object",
            "properties": {
                "budget": {"type": "number"},
                "ignore_default_budget": {"type": "boolean"},
            },
        },
    },
    {
        "name": "place_order",
        "description": "Place an order using a valid confirmation_id after explicit user confirmation.",
        "parameters": {
            "type": "object",
            "properties": {
                "confirmation_id": {"type": "string"},
                "reconfirmed_above_2000": {"type": "boolean"},
            },
            "required": ["confirmation_id"],
        },
    },
    {
        "name": "track_order",
        "description": "Track the status of an order belonging to the user.",
        "parameters": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "cancel_order",
        "description": "Cancel an eligible order (PLACED or ACCEPTED) belonging to the user.",
        "parameters": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
]


class BaseToolExecutor(ABC):
    @abstractmethod
    def execute(self, user_id: str, name: str, args: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError


class DirectServiceToolExecutor(BaseToolExecutor):
    """Executes Genie tools directly against the shared core.services layer."""

    def __init__(self, db: Database | None = None):
        self.db = db

    def execute(self, user_id: str, name: str, args: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            data = self._dispatch(user_id, name, args)
            return {
                "ok": True,
                "data": data,
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            }
        except DomainError as exc:
            return {
                "ok": False,
                "error": exc.message,
                "code": exc.error_code,
                "details": exc.details,
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            }
        except Exception as exc:
            return {
                "ok": False,
                "error": str(exc),
                "code": "TOOL_EXECUTION_ERROR",
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            }

    def _dispatch(self, user_id: str, name: str, args: dict[str, Any]) -> Any:
        if name == "search_restaurants":
            results = restaurant_service.search_restaurants(
                user_id=user_id,
                city=args.get("city"),
                cuisine=args.get("cuisine"),
                diet=args.get("diet"),
                min_rating=args.get("min_rating"),
                max_price_band=args.get("max_price_band"),
                max_eta=args.get("max_eta"),
                query_text=args.get("query"),
                limit=int(args.get("limit", 10)),
                db=self.db,
            )
            return {"restaurants": results, "count": len(results)}
        if name == "get_menu":
            data = menu_service.get_menu(
                restaurant_id=args["restaurant_id"],
                user_id=user_id,
                diet=args.get("diet"),
                jain_only=args.get("jain_only"),
                exclude_allergens=args.get("exclude_allergens"),
                max_price=args.get("max_price"),
                max_spice=args.get("max_spice"),
                min_rating=args.get("min_rating"),
                db=self.db,
            )
            return {
                "restaurant_id": data["restaurant"]["restaurant_id"],
                "restaurant_name": data["restaurant"]["name"],
                "is_open": data["restaurant"]["is_open"],
                "dishes": data["dishes"][:12],
                "total_dishes": data["total_dishes"],
            }
        if name == "add_to_cart":
            return cart_service.add_to_cart(
                user_id=user_id,
                dish_id=args["dish_id"],
                quantity=int(args.get("quantity", 1)),
                replace_restaurant=bool(args.get("replace_restaurant", False)),
                db=self.db,
            )
        if name == "update_cart_item":
            return cart_service.update_cart_item(
                user_id=user_id,
                dish_id=args["dish_id"],
                quantity=int(args["quantity"]),
                db=self.db,
            )
        if name == "view_cart":
            return cart_service.get_cart(user_id=user_id, db=self.db)
        if name == "preview_order":
            return order_service.preview_order(
                user_id=user_id,
                request_budget=args.get("budget"),
                ignore_default_budget=bool(args.get("ignore_default_budget", False)),
                db=self.db,
            )
        if name == "place_order":
            return order_service.place_order(
                user_id=user_id,
                confirmation_id=args["confirmation_id"],
                reconfirmed_above_2000=bool(args.get("reconfirmed_above_2000", False)),
                db=self.db,
            )
        if name == "track_order":
            return order_service.track_order(user_id=user_id, order_id=args["order_id"], db=self.db)
        if name == "cancel_order":
            return order_service.cancel_order(
                user_id=user_id, order_id=args["order_id"], db=self.db
            )
        raise ValueError(f"Unknown tool '{name}'.")


class MCPToolExecutor(BaseToolExecutor):
    """Executes Genie tools over Streamable HTTP MCP using the user's Bearer token."""

    def __init__(self, bearer_token: str, mcp_url: str | None = None, db: Database | None = None):
        self.bearer_token = bearer_token
        self.mcp_url = mcp_url or settings.MCP_BASE_URL
        self._fallback_direct = DirectServiceToolExecutor(db=db)

    def execute(self, user_id: str, name: str, args: dict[str, Any]) -> dict[str, Any]:
        mcp_name = name
        mcp_args = dict(args)
        if name == "update_cart_item":
            qty = int(mcp_args.get("quantity", 0))
            if qty >= 1:
                mcp_name = "add_to_cart"
                mcp_args = {
                    "dish_id": mcp_args["dish_id"],
                    "quantity": qty,
                    "set_quantity": True,
                }
            else:
                # Quantity 0 removes item via shared cart_service
                return self._fallback_direct.execute(user_id, name, args)

        t0 = time.perf_counter()
        try:
            res = self._run_coro(self._call_mcp(mcp_name, mcp_args))
            res["duration_ms"] = round((time.perf_counter() - t0) * 1000, 2)
            return res
        except Exception as exc:
            return {
                "ok": False,
                "error": str(exc),
                "code": "MCP_CLIENT_ERROR",
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            }

    @staticmethod
    def _run_coro(coro):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()

    async def _call_mcp(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(
            headers={"Authorization": f"Bearer {self.bearer_token}"},
            timeout=30.0,
        ) as http_client:
            async with streamable_http_client(self.mcp_url, http_client=http_client) as (
                read_stream,
                write_stream,
                _,
            ):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.call_tool(name, args)
                    raw_text = result.content[0].text if result.content else "{}"
                    if result.isError:
                        return {"ok": False, "error": raw_text, "code": "MCP_TOOL_ERROR"}
                    return {"ok": True, "data": json.loads(raw_text)}
