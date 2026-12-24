# Twiggy Genie — Development Log

## Phase 0: Requirements and Architecture Validation (2026-12-24)

### Activities Completed
- Inspected `twiggy_genie_v1/README.md`, `restaurants.json`, `restaurants.csv`, `dishes.json`, `dishes.csv`, and `intents.json`.
- Verified exact dataset counts: 120 restaurants (`R001`–`R120`), 3,000 dishes (`D0001`–`D3000`, 25 per restaurant), 40 sample intents.
- Identified 8 prompt-injection descriptions (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) and 9 closed restaurants (`is_open: false`).
- Identified dataset nuances:
  - Source JSON uses `id` rather than `restaurant_id`/`dish_id`.
  - `spice_level` ranges `0..5` (not `1..5`).
  - `price_band` ranges `1..3` (not `1..4`).
  - `intents.json` uses lowercase `"jain"` while the API contract specifies `"Jain"` — we will support both case-insensitively and normalize.
- Verified local toolchain: Python 3.13.7, Node v22.19.0, npm 10.9.3.
- Produced `docs/ARCHITECTURE.md`, `docs/DATASET_ANALYSIS.md`, `docs/REQUIREMENTS_CHECKLIST.md`, and `docs/DEVELOPMENT_LOG.md`.

## Phase 1: Project Initialization (2026-12-24)

### Activities Completed
- Created project directory layout (`frontend/`, `backend/`, `data/`, `evaluation/`, `docs/`).
- Copied dataset files into `data/` (`restaurants.json`, `dishes.json`, `intents.json`, CSVs, `README.md`).
- Initialized Python 3.13 virtual environment at `backend/.venv` and installed 63 dependencies (`django`, `djangorestframework`, `django-cors-headers`, `pymongo`, `pydantic`, `pyjwt`, `bcrypt`, `mcp`, `google-genai`, `pytest`, `black`, `ruff`, etc.).
- Configured Django (`backend/config/settings.py`, `urls.py`, `wsgi.py`, `asgi.py`), CORS, `.env.example`, and `GET /api/health/`.
- Implemented `backend/core/repositories/mongo.py` with `get_mongo_client`, `get_db`, and `check_mongo_health`.
- Initialized React + Vite + TypeScript + Tailwind CSS v4 frontend (`frontend/`), installed 113 npm packages, and verified production build (`tsc -b && vite build`).
- Verified MongoDB connectivity (`{'connected': True, 'database': 'twiggy_genie'}`) and `test_health.py`.

## Phase 2: Database and Data Import (2026-12-24)

### Activities Completed
- Implemented Pydantic validation schemas in `backend/core/repositories/schemas.py`.
- Added idempotent index creation (`ensure_indexes`) in `backend/core/repositories/mongo.py`.
- Implemented all 7 repositories: `UserRepository`, `RestaurantRepository`, `DishRepository`, `CartRepository`, `OrderRepository`, `ConfirmationRepository`, `ConversationRepository`.
- Implemented idempotent dataset importer (`backend/core/utils/import_dataset.py` and `manage.py import_dataset`).
- Imported 120 restaurants (`R001`–`R120`) and 3,000 dishes (`D0001`–`D3000`) into MongoDB (`twiggy_genie`) with 0 rejected records.
- Documented schema and indexes in `docs/DATABASE_SCHEMA.md`.
- Executed and passed all 5 unit/integration tests (`test_health.py` + `test_repositories.py`).

## Phase 3: Authentication and User Management (2026-12-24)

### Activities Completed
- Implemented domain exception hierarchy (`core/exceptions/errors.py`) and DRF exception handler (`core/exceptions/drf_handler.py`).
- Implemented geographic utilities & deterministic city centroids (`core/utils/geo.py`).
- Implemented shared bcrypt + PyJWT authentication service (`core/authentication/jwt_service.py`) and DRF `BearerJWTAuthentication` (`core/authentication/drf_auth.py`).
- Implemented user service (`core/services/user_service.py`) handling registration, login, profile retrieval/updates, diet/allergen normalization (`veg`, `nonveg`, `Jain`/`jain`, `eggetarian`), and eval-user token generation.
- Exposed REST endpoints: `POST /api/auth/register`, `POST /api/auth/login`, `GET/PATCH /api/auth/me`, and `POST /api/eval/token`.
- Executed `backend/tests/test_auth.py` and full regression suite.

## Phase 4: Commerce Backend (2026-12-24)

### Activities Completed
- Implemented central guardrails (`core/validators/guardrails.py`): dietary compatibility (`veg`, `Jain`, `eggetarian`, `nonveg`), conservative allergen checking, budget enforcement, restaurant/dish availability.
- Implemented Haversine ETA & delivery fee service (`core/services/eta_service.py`, 25 km/h average speed, min 5 min travel time).
- Implemented shared commerce services: `restaurant_service.py`, `menu_service.py`, `cart_service.py` (single-restaurant policy), `order_service.py` (preview, short-lived confirmation IDs, atomic confirmation consumption, >₹2,000 re-confirmation, tracking, cancellation).
- Implemented background order lifecycle simulator (`simulator/order_simulator.py`) advancing `PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED`.
- Exposed thin DRF REST endpoints under `/api/restaurants/`, `/api/cart/`, and `/api/orders/`.
- Verified all 21 backend tests (`test_health.py`, `test_repositories.py`, `test_auth.py`, `test_commerce.py`).

## Phase 5: MCP Server Implementation (2026-12-24)

### Activities Completed
- Implemented remote Streamable HTTP MCP server using `mcp==1.30.0` (`FastMCP` with `stateless_http=True`, `json_response=True`, endpoint `/mcp`) in `backend/mcp_server/server.py`.
- Implemented `BearerAuthMiddleware` and `ContextVar`-based authenticated user context (`backend/mcp_server/auth.py`) reusing `authenticate_bearer_token`.
- Defined typed Pydantic output schemas in `backend/mcp_server/schemas.py`.
- Implemented all 8 MCP tools in `backend/mcp_server/tools/commerce_tools.py` delegating directly to `core/services/`: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.
- Documented tools and schemas in `docs/MCP_TOOLS.md`.
- Executed end-to-end Streamable HTTP MCP client tests (`backend/tests/test_mcp.py`) verifying auth rejection, 8-tool discovery, allergen enforcement, order placement, cross-user isolation, and cancellation.

## Phase 6: Genie AI Agent (2026-12-24)

### Activities Completed
- Implemented modular AI client interface (`BaseAIClient`) and Google Gemini implementation (`GeminiAIClient`) in `backend/agent/gemini_client.py`.
- Implemented system prompt builder (`backend/agent/prompts.py`) and prompt-injection + confirmation-gating helpers (`backend/agent/safety.py`).
- Implemented dual tool executor (`DirectServiceToolExecutor` and `MCPToolExecutor` over Streamable HTTP) in `backend/agent/tool_executor.py`.
- Implemented conversation persistence (`backend/agent/conversation.py`) and `GenieAgent` orchestrator (`backend/agent/genie.py`).
- Exposed Genie chat APIs: `GET/POST /api/chat/` and `GET /api/chat/<conversation_id>/`.
- Executed `backend/tests/test_agent.py` and full regression suite.

## Phase 7: React Genie Frontend (2026-12-24)

### Activities Completed
- Implemented TypeScript domain types (`src/types/index.ts`), Axios API client with Bearer JWT interceptor (`src/api/client.ts`), and Zustand application store (`src/store/useAppStore.ts`).
- Implemented all 10 required components: `ChatWindow`, `ChatMessage`, `ChatInput`, `CartPanel`, `OrderPreview`, `ConfirmationDialog`, `ToolCallTrace`, `OrderTracker`, `RestaurantCard`, `DishCard`, plus `Navbar`.
- Implemented all 5 required pages: `RegisterPage`, `LoginPage`, `GenieChatPage`, `OrdersPage`, `OrderDetailPage` with React Router.
- Verified TypeScript compilation and Vite production bundle (`tsc -b && vite build`).

## Phase 8: Automated Evaluation and Security Testing (2026-12-24)

### Activities Completed
- Implemented evaluation metrics calculator (`evaluation/metrics.py`), 15 mandatory adversarial security tests (`evaluation/test_cases.py`), and reproducible runner (`evaluation/run_evals.py`).
- Executed all 40 intents from `data/intents.json` against real MongoDB state in `--mode deterministic`: 40/40 PASSED (100%), 0 safety violations.
- Verified live Gemini API integration:
  - Preserved `thought_signature` for Gemini 3 multi-turn function calling in `backend/agent/gemini_client.py` and `backend/agent/genie.py`, and capped `get_menu` payloads to 12 dishes.
  - `gemini-3.1-flash-lite-preview` passed 1/1 live intent (6 tool calls, 20,542 input tokens, 241 output tokens, $0.003226, 0 safety violations).
  - `gemini-3-flash-preview` passed Intents 2, 3, and 4 before hitting the Google AI Studio Free Tier daily limit (20 requests/day).
- Executed all 15 mandatory adversarial tests: 15/15 PASSED.
- Generated `evaluation/results/report.json` and `evaluation/results/report.md`.

## Phases 9 & 10: Audit Fixes, Deployment Prep & Final Delivery (2026-12-24)

### Activities Completed
- Conducted comprehensive audit and documented findings in `docs/COMPREHENSIVE_PROJECT_AUDIT.md`.
- Wired `ChatView` to `MCPToolExecutor` (`GENIE_USE_MCP=True`), added `OrdersConfig.ready()` + `manage.py run_simulator`, and invalidated `active_preview` on cart mutations in `GenieAgent`.
- Added concurrent multi-user MCP isolation test and `GenieAgent` + `MCPToolExecutor` integration test (`30/30` pytest tests passing).
- Added conversation reload persistence and Profile & Guardrails editor modal in React frontend (`tsc -b && vite build` passing).
- Added production deployment configs (`backend/Dockerfile`, `backend/Dockerfile.mcp`, `docker-compose.yml`, `render.yaml`, `frontend/vercel.json`) and logging/security hardening in `settings.py`.
- Completed `README.md`, `docs/API_CONTRACTS.md`, and `docs/FINAL_COMPLETION_REPORT.md`.
