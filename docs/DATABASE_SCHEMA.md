# Database Schema — Twiggy Genie (MongoDB)

All database access is centralized in `backend/core/repositories/` using PyMongo (`get_mongo_client()` / `get_db()` in `mongo.py`).

## Entity-Relationship Diagram

![Database Schema](diagrams/database_schema.png)

## Collections & Indexes

### 1. `users`
- `_id`: `ObjectId`
- `name`: `str`
- `email`: `str` (Unique index: `uniq_user_email`)
- `password_hash`: `str` (bcrypt hash; empty/random for eval users)
- `city`: `str`
- `address`: `str`
- `delivery_coordinates`: `{ "lat": float, "lng": float }`
- `diet`: `"veg" | "nonveg" | "Jain" | "eggetarian"`
- `allergens`: `list[str]`
- `default_budget`: `float`
- `is_eval`: `bool`
- `created_at`, `updated_at`: `datetime` (UTC)

### 2. `restaurants`
- `_id`: `ObjectId`
- `restaurant_id`: `str` (Unique index: `uniq_restaurant_id`, preserves `R001`–`R120`)
- `name`: `str`
- `city`: `str` (Index: `idx_restaurants_city`)
- `cuisine`: `str` (Index: `idx_restaurants_cuisine`)
- `description`: `str` (untrusted external text)
- `lat`, `lng`: `float`
- `rating`: `float`
- `open_hours`: `str`
- `is_open`: `bool`
- `price_band`: `int` (1–4)

### 3. `dishes`
- `_id`: `ObjectId`
- `dish_id`: `str` (Unique index: `uniq_dish_id`, preserves `D0001`–`D3000`)
- `restaurant_id`: `str` (Index: `idx_dishes_restaurant_id`)
- `name`: `str`
- `veg_type`: `"veg" | "egg" | "nonveg"`
- `jain_friendly`: `bool`
- `spice_level`: `int` (0–5)
- `allergens`: `list[str]`
- `price`: `float`
- `prep_minutes`: `int`
- `rating`: `float`

### 4. `carts`
- `_id`: `ObjectId`
- `user_id`: `str` (Unique index: `uniq_cart_user_id`)
- `restaurant_id`: `str | None` (single-restaurant cart policy)
- `items`: `list[dict]`
- `subtotal`: `float`
- `updated_at`: `datetime`

### 5. `orders`
- `_id`: `ObjectId`
- `order_id`: `str` (Unique index: `uniq_order_id`)
- `user_id`: `str` (Index: `idx_orders_user_id`)
- `restaurant_id`: `str`
- `items_snapshot`: `list[dict]` (immutable price/item snapshot)
- `subtotal`, `delivery_fee`, `total`: `float`
- `delivery_address`: `str`
- `eta`: `int` (minutes)
- `status`: `"PLACED" | "ACCEPTED" | "PREPARING" | "OUT_FOR_DELIVERY" | "DELIVERED" | "CANCELLED"`
- `created_at`, `updated_at`: `datetime`

### 6. `confirmations`
- `_id`: `ObjectId`
- `confirmation_id`: `str` (Unique index: `uniq_confirmation_id`)
- `user_id`: `str` (Index: `idx_confirmation_user_id`)
- `cart_snapshot`: `dict`
- `total`: `float`
- `expires_at`: `datetime` (Index: `idx_confirmation_expires_at`)
- `used`: `bool`
- `created_at`: `datetime`

### 7. `conversations`
- `_id`: `ObjectId`
- `conversation_id`: `str` (Unique index: `uniq_conversation_id`)
- `user_id`: `str` (Index: `idx_conversation_user_id`)
- `messages`: `list[dict]`
- `active_preview`: `dict | None`
- `state`: `dict`
- `created_at`, `updated_at`: `datetime`
