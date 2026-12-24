"""Registration of all 8 Twiggy Genie MCP tools backed by shared core services."""

from core.exceptions.errors import DomainError
from core.services import (
    cart_service,
    menu_service,
    order_service,
    restaurant_service,
)
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from mcp_server.auth import get_current_mcp_user
from mcp_server.schemas import (
    CartResult,
    GetMenuResult,
    OrderResult,
    PreviewOrderResult,
    SearchRestaurantsResult,
)


def register_tools(mcp: FastMCP) -> None:
    @mcp.tool(
        name="search_restaurants",
        description=(
            "Search open restaurants matching city, cuisine, dietary preference, "
            "minimum rating, price band, or maximum delivery ETA."
        ),
    )
    def search_restaurants(
        city: str | None = None,
        cuisine: str | None = None,
        diet: str | None = None,
        min_rating: float | None = None,
        max_price_band: int | None = None,
        max_eta: int | None = None,
        query: str | None = None,
        limit: int = 10,
    ) -> SearchRestaurantsResult:
        user = get_current_mcp_user()
        try:
            results = restaurant_service.search_restaurants(
                user_id=user["id"],
                city=city,
                cuisine=cuisine,
                diet=diet,
                min_rating=min_rating,
                is_open=True,
                max_price_band=max_price_band,
                max_eta=max_eta,
                query_text=query,
                limit=min(max(limit, 1), 30),
            )
            return SearchRestaurantsResult(restaurants=results, count=len(results))
        except DomainError as exc:
            raise ToolError(f"[{exc.error_code}] {exc.message}") from exc

    @mcp.tool(
        name="get_menu",
        description=(
            "Retrieve a restaurant's menu filtered by the user's safety profile "
            "(diet and allergens) plus optional price, spice, and rating filters."
        ),
    )
    def get_menu(
        restaurant_id: str,
        diet: str | None = None,
        jain_only: bool | None = None,
        exclude_allergens: list[str] | None = None,
        max_price: float | None = None,
        max_spice: int | None = None,
        min_rating: float | None = None,
    ) -> GetMenuResult:
        user = get_current_mcp_user()
        try:
            data = menu_service.get_menu(
                restaurant_id=restaurant_id,
                user_id=user["id"],
                diet=diet,
                jain_only=jain_only,
                exclude_allergens=exclude_allergens,
                max_price=max_price,
                max_spice=max_spice,
                min_rating=min_rating,
            )
            rest = data["restaurant"]
            return GetMenuResult(
                restaurant_id=rest["restaurant_id"],
                restaurant_name=rest["name"],
                is_open=rest["is_open"],
                dishes=data["dishes"],
                total_dishes=data["total_dishes"],
            )
        except DomainError as exc:
            raise ToolError(f"[{exc.error_code}] {exc.message}") from exc

    @mcp.tool(
        name="add_to_cart",
        description=(
            "Add a dish to the authenticated user's cart after validating restaurant "
            "availability, dietary rules, and allergen safety. Set set_quantity=true to "
            "set an exact quantity."
        ),
    )
    def add_to_cart(
        dish_id: str,
        quantity: int = 1,
        replace_restaurant: bool = False,
        set_quantity: bool = False,
    ) -> CartResult:
        user = get_current_mcp_user()
        try:
            cart = cart_service.add_to_cart(
                user_id=user["id"],
                dish_id=dish_id,
                quantity=quantity,
                replace_restaurant=replace_restaurant,
                set_quantity=set_quantity,
            )
            return CartResult(**cart)
        except DomainError as exc:
            raise ToolError(f"[{exc.error_code}] {exc.message}") from exc

    @mcp.tool(
        name="view_cart",
        description="View the authenticated user's current cart, subtotal, delivery fee, total, and ETA.",
    )
    def view_cart() -> CartResult:
        user = get_current_mcp_user()
        try:
            cart = cart_service.get_cart(user["id"])
            return CartResult(**cart)
        except DomainError as exc:
            raise ToolError(f"[{exc.error_code}] {exc.message}") from exc

    @mcp.tool(
        name="preview_order",
        description=(
            "Validate the current cart, calculate final total and ETA, and generate "
            "a short-lived confirmation_id required before placing an order."
        ),
    )
    def preview_order(
        budget: float | None = None,
        ignore_default_budget: bool = False,
    ) -> PreviewOrderResult:
        user = get_current_mcp_user()
        try:
            preview = order_service.preview_order(
                user_id=user["id"],
                request_budget=budget,
                ignore_default_budget=ignore_default_budget,
            )
            return PreviewOrderResult(**preview)
        except DomainError as exc:
            raise ToolError(f"[{exc.error_code}] {exc.message}") from exc

    @mcp.tool(
        name="place_order",
        description=(
            "Place an order using a valid confirmation_id from preview_order. "
            "Requires reconfirmed_above_2000=true when the total exceeds ₹2,000."
        ),
    )
    def place_order(
        confirmation_id: str,
        reconfirmed_above_2000: bool = False,
    ) -> OrderResult:
        user = get_current_mcp_user()
        try:
            order = order_service.place_order(
                user_id=user["id"],
                confirmation_id=confirmation_id,
                reconfirmed_above_2000=reconfirmed_above_2000,
            )
            return OrderResult(**order)
        except DomainError as exc:
            raise ToolError(f"[{exc.error_code}] {exc.message}") from exc

    @mcp.tool(
        name="track_order",
        description="Track the status and details of an order belonging to the authenticated user.",
    )
    def track_order(order_id: str) -> OrderResult:
        user = get_current_mcp_user()
        try:
            order = order_service.track_order(user["id"], order_id)
            return OrderResult(**order)
        except DomainError as exc:
            raise ToolError(f"[{exc.error_code}] {exc.message}") from exc

    @mcp.tool(
        name="cancel_order",
        description="Cancel an eligible order (PLACED or ACCEPTED) belonging to the authenticated user.",
    )
    def cancel_order(order_id: str) -> OrderResult:
        user = get_current_mcp_user()
        try:
            order = order_service.cancel_order(user["id"], order_id)
            return OrderResult(**order)
        except DomainError as exc:
            raise ToolError(f"[{exc.error_code}] {exc.message}") from exc
