# API Contracts — Twiggy Genie

Base URL (local): `http://localhost:8000`
Authentication: `Authorization: Bearer <JWT>` (except `/api/health/`, `/api/auth/register`, `/api/auth/login`, and `/api/eval/token`).

## Health
- `GET /api/health/` → `200 OK` `{ "status": "ok", "service": "twiggy-genie-backend", "mongodb": { "connected": true, "database": "twiggy_genie" } }`

## Authentication & Profile
- `POST /api/auth/register`
  - Body: `{ "name", "email", "password", "city", "address?", "diet?", "allergens?", "default_budget?" }`
  - Returns `201 Created`: `{ "token": "...", "user": { ... } }`
- `POST /api/auth/login`
  - Body: `{ "email", "password" }`
  - Returns `200 OK`: `{ "token": "...", "user": { ... } }`
- `GET /api/auth/me` (Auth required)
  - Returns `200 OK`: `{ "user": { ... } }`
- `PATCH /api/auth/me` (Auth required)
  - Body: any subset of `{ "name", "city", "address", "delivery_coordinates", "diet", "allergens", "default_budget" }`
  - Returns `200 OK`: `{ "user": { ... } }`
- `POST /api/eval/token`
  - Body: `{ "diet": "veg" | "nonveg" | "Jain" | "eggetarian", "allergens": ["peanut"], "city": "Pune", "budget": 500 }`
  - Returns `201 Created`: `{ "token": "..." }`

## Restaurants & Menus (Auth required)
- `GET /api/restaurants/?city=&cuisine=&min_rating=&is_open=&price_band=&max_eta=&diet=&q=`
  - Returns `200 OK`: `{ "restaurants": [...], "count": int }`
- `GET /api/restaurants/<restaurant_id>/menu/?diet=&jain_only=&exclude_allergens=&max_price=&max_spice=&min_rating=`
  - Returns `200 OK`: `{ "restaurant": {...}, "dishes": [...], "total_dishes": int }`

## Cart (Auth required)
- `GET /api/cart/` → `200 OK`: `{ "cart": { ... } }`
- `DELETE /api/cart/` → `200 OK`: `{ "cart": { ...empty... } }`
- `POST /api/cart/items/` → Body: `{ "dish_id", "quantity", "replace_restaurant?" }` → `200 OK`: `{ "cart": { ... } }`
- `PATCH /api/cart/items/<dish_id>/` → Body: `{ "quantity" }` → `200 OK`: `{ "cart": { ... } }`
- `DELETE /api/cart/items/<dish_id>/` → `200 OK`: `{ "cart": { ... } }`

## Orders (Auth required)
- `POST /api/orders/preview/` → Body: `{ "budget?", "ignore_default_budget?" }` → `200 OK`: `{ "preview": { "confirmation_id", ... } }`
- `POST /api/orders/` → Body: `{ "confirmation_id", "reconfirmed_above_2000?" }` → `201 Created`: `{ "order": { ... } }`
- `GET /api/orders/` → `200 OK`: `{ "orders": [...] }`
- `GET /api/orders/<order_id>/` → `200 OK`: `{ "order": { ... } }`
- `POST /api/orders/<order_id>/cancel/` → `200 OK`: `{ "order": { ... } }`

## Genie AI Chat (Auth required)
- `GET /api/chat/` → `200 OK`: `{ "conversations": [...] }`
- `POST /api/chat/` → Body: `{ "message", "conversation_id?" }` → `200 OK`: `{ "conversation_id", "reply", "tool_calls", "cart", "active_preview", "order", "usage", "latency_ms" }`
- `GET /api/chat/<conversation_id>/` → `200 OK`: `{ "conversation": { ... } }`

## Error Format
All domain errors return structured JSON:
```json
{
  "error": "Human-readable error message",
  "code": "MACHINE_READABLE_CODE",
  "details": {}
}
```
