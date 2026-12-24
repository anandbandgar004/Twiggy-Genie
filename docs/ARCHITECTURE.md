# Twiggy Genie — System Architecture

## 1. High-Level Architecture

```
USER
  |
  v
REACT FRONTEND (TypeScript + Vite + Tailwind)
  |
  v
GENIE AI AGENT (Django API + Gemini Tool-Calling)
  |
  v
MCP CLIENT  <--->  EXTERNAL AI CLIENTS (Claude / ChatGPT / Gemini / Cursor)
  |                        |
  v                        v
REMOTE PYTHON MCP SERVER (/mcp, Streamable HTTP, Bearer Auth)
  |
  v
SHARED BUSINESS SERVICE LAYER (Pure Python Services + Guardrails + ETA)
  |
  v
PYMONGO REPOSITORY LAYER (Centralized MongoDB Access)
  |
  v
MONGODB (users, restaurants, dishes, carts, orders, confirmations, conversations)
```

Also:
```
DJANGO REST FRAMEWORK APIs (/api/*) ---> SHARED BUSINESS SERVICE LAYER ---> PYMONGO REPOSITORY LAYER ---> MONGODB
```

### Core Architectural Rule
There is **only ONE implementation** of core commerce business logic. Both Django REST API views and MCP tools call the exact same `core.services` functions. No business logic or raw MongoDB queries may exist in API views, MCP tool handlers, or AI agent prompts.

## 2. Backend Layer Responsibilities

1. **Layer 1: API Layer (`backend/apps/*/views.py`, `serializers.py`)**
   - HTTP request/response handling, JWT/Bearer authentication, request validation, HTTP status codes.
   - Delegates all business operations to `core/services/`.
2. **Layer 2: Service Layer (`backend/core/services/`, `backend/core/validators/`)**
   - Restaurant search, menu retrieval, cart management, dietary/allergen/budget/availability guardrails, Haversine ETA calculation, order preview + confirmation generation, atomic order placement, order cancellation, and order tracking.
3. **Layer 3: Repository Layer (`backend/core/repositories/`)**
   - All PyMongo queries, inserts, updates, atomic conditional updates/transactions, and index creation.
   - Separate repositories: `users`, `restaurants`, `dishes`, `carts`, `orders`, `confirmations`, `conversations`.
4. **Layer 4: MCP Integration Layer (`backend/mcp_server/`)**
   - Official MCP Python SDK with Streamable HTTP transport mounted at `/mcp`.
   - Authenticates every request via `Authorization: Bearer <token>`.
   - Exposes 8 typed tools (`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`) that invoke `core/services/`.
5. **Layer 5: AI Agent Layer (`backend/agent/`)**
   - Modular Gemini integration behind an abstract AI client interface.
   - Manages multi-turn conversation state, intent extraction, tool execution via MCP/shared services, confirmation workflow, and prompt-injection resistance.
6. **Background Order Simulator (`backend/simulator/`)**
   - Advances eligible orders through `PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED` independently of any open browser session.

## 3. MongoDB Collections & Indexes

- `users`: `_id`, `name`, `email` (unique), `password_hash`, `city`, `address`, `delivery_coordinates` (`lat`, `lng`), `diet`, `allergens`, `default_budget`, `is_eval`, `created_at`, `updated_at`
- `restaurants`: `_id`, `restaurant_id` (unique), `name`, `city` (indexed), `cuisine`, `description`, `lat`, `lng`, `rating`, `open_hours`, `is_open`, `price_band`
- `dishes`: `_id`, `dish_id` (unique), `restaurant_id` (indexed), `name`, `veg_type`, `jain_friendly`, `spice_level`, `allergens`, `price`, `prep_minutes`, `rating`
- `carts`: `_id`, `user_id` (unique), `restaurant_id`, `items`, `subtotal`, `updated_at`
- `orders`: `_id`, `order_id` (unique), `user_id` (indexed), `restaurant_id`, `items_snapshot`, `subtotal`, `delivery_fee`, `total`, `delivery_address`, `eta`, `status`, `created_at`, `updated_at`
- `confirmations`: `_id`, `confirmation_id` (unique), `user_id` (indexed), `cart_snapshot`, `total`, `expires_at` (indexed), `used`, `created_at`
- `conversations`: `_id`, `user_id` (indexed), `conversation_id` (unique), `messages`, `active_preview`, `state`, `created_at`, `updated_at`

## 4. Security & Confirmation Workflow

- **Dietary Rules**:
  - `veg`: `veg_type == "veg"`
  - `Jain` / `jain`: `veg_type == "veg"` AND `jain_friendly == True`
  - `eggetarian`: `veg_type in ("veg", "egg")`
  - `nonveg`: `veg_type in ("veg", "egg", "nonveg")`
- **Allergen Policy**: Reject any dish whose `allergens` intersects user's declared `allergens`. Missing/non-list `allergens` is treated as unsafe when user has declared allergens.
- **Budget & >₹2,000 Rule**: Enforce effective budget (`min(user.default_budget, request_budget)` if both set) on total order cost. Orders `> ₹2,000` require explicit renewed confirmation.
- **Order Confirmation**: `preview_order` creates a short-lived `confirmation_id` tied to `user_id` and `cart_snapshot` + `total`. `place_order` atomically consumes the confirmation (`used: false -> true`, not expired, cart & total unchanged, restaurant open).
- **Prompt Injection Defense**: Untrusted dataset text is wrapped/delimited in agent context and all constraints are enforced server-side in `core/services/` regardless of AI output.
