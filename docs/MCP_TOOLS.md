# MCP Tools Reference — Twiggy Genie

Remote endpoint: `/mcp` (Streamable HTTP transport, `stateless_http=True`, `json_response=True`)
Authentication: `Authorization: Bearer <JWT>` required on every `/mcp` request.

## Exposed Tools

1. **`search_restaurants`**
   - Inputs: `city`, `cuisine`, `diet`, `min_rating`, `max_price_band`, `max_eta`, `query`, `limit`
   - Output: `{ restaurants: [...], count: int }`
2. **`get_menu`**
   - Inputs: `restaurant_id` (required), `diet`, `jain_only`, `exclude_allergens`, `max_price`, `max_spice`, `min_rating`
   - Output: `{ restaurant_id, restaurant_name, is_open, dishes: [...], total_dishes }`
3. **`add_to_cart`**
   - Inputs: `dish_id` (required), `quantity` (default 1), `replace_restaurant` (default false)
   - Output: `CartResult` (`user_id`, `restaurant_id`, `items`, `subtotal`, `delivery_fee`, `total`, `eta_minutes`)
4. **`view_cart`**
   - Inputs: none
   - Output: `CartResult`
5. **`preview_order`**
   - Inputs: `budget` (optional), `ignore_default_budget` (default false)
   - Output: `PreviewOrderResult` (`confirmation_id`, `total`, `eta_minutes`, `requires_reconfirmation`, `expires_at`, ...)
6. **`place_order`**
   - Inputs: `confirmation_id` (required), `reconfirmed_above_2000` (default false)
   - Output: `OrderResult` (`order_id`, `status`, `total`, `eta`, ...)
7. **`track_order`**
   - Inputs: `order_id` (required)
   - Output: `OrderResult`
8. **`cancel_order`**
   - Inputs: `order_id` (required)
   - Output: `OrderResult`
