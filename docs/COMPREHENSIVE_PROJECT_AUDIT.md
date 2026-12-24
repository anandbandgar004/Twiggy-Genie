# Comprehensive Project Audit — Twiggy Genie

**Audit Date**: 2026-12-24  
**Scope**: Full-stack inspection of `backend/`, `mcp_server/`, `agent/`, `simulator/`, `frontend/`, `evaluation/`, `docs/`, and root configuration after Phases 0–8.

---

## 1. Requirement-by-Requirement Audit Matrix

| Req | Requirement | Classification | Evidence & Notes |
|---|---|---|---|
| **M1.1** | Registration, login, JWT, bcrypt password hashing | **PASSED** | `core/authentication/jwt_service.py`, `core/services/user_service.py`, `apps/accounts/views.py`, `tests/test_auth.py` (9/9 passed). |
| **M1.2** | Profile (city, address, coords, diet, allergens, budget) + updates | **PARTIAL** | Backend `GET/PATCH /api/auth/me` works and is tested; Frontend lacks a profile view/edit UI. |
| **M1.3** | Supported diets (`veg`, `nonveg`, `Jain`, `eggetarian`) | **PASSED** | `user_service.normalize_diet` & `guardrails.is_diet_compatible` handle exact contract casing + lowercase `jain`. |
| **M1.4** | `POST /api/eval/token` creates fresh eval user + Bearer JWT | **PASSED** | `apps/evaluations/views.py`, `user_service.create_eval_user_and_token`, verified in `test_auth.py`. |
| **M2.1** | Restaurant search (city, cuisine, rating, availability, price, ETA) | **PASSED** | `core/services/restaurant_service.py` + `tests/test_commerce.py`. |
| **M2.2** | Menu retrieval with diet/Jain/allergen/price/spice/rating filters | **PASSED** | `core/services/menu_service.py` + `tests/test_commerce.py`. |
| **M2.3** | Cart management (add, update, remove, view, clear, single-restaurant) | **PASSED** | `core/services/cart_service.py` + `tests/test_commerce.py`. |
| **M2.4** | Haversine ETA calculation (`prep_minutes + travel_time`) | **PASSED** | `core/services/eta_service.py` + `core/utils/geo.py` with deterministic city centroids for eval users. |
| **M2.5** | Order preview, confirmation ID, placement, tracking, cancellation | **PASSED** | `core/services/order_service.py` enforces atomic confirmation consumption, expiry, cart/price snapshot matching, >₹2,000 reconfirmation, and ownership. |
| **M2.6** | Background order simulator (`PLACED -> ... -> DELIVERED`) | **FAILED** | `simulator/order_simulator.py` exists and works in unit tests, **but `start_background_simulator()` is never started** by Django (`apps/orders/apps.py` / management command missing). |
| **M3.1** | Remote MCP server at `/mcp` (Python SDK, Streamable HTTP) | **PASSED** | `backend/mcp_server/server.py` (`FastMCP`, `stateless_http=True`, `/mcp`), verified with `streamable_http_client`. |
| **M3.2** | All 8 typed MCP tools with Bearer auth & shared services | **PARTIAL** | All 8 tools work and delegate to `core/services/`; concurrent multi-user MCP isolation test not yet executed. |
| **M4.1** | Genie AI Agent uses `MCPToolExecutor` in production | **FAILED** | `apps/chat/views.py` calls `GenieAgent()` which defaults to `DirectServiceToolExecutor`, bypassing `/mcp` in production! |
| **M4.2** | Genie multi-turn NLU, clarifications, tool trace, confirmation | **PARTIAL** | Orchestration works and is tested in `test_agent.py`; `GenieAgent` should also clear `active_preview` when cart-mutating tools run, and `MCPToolExecutor` needs clean sync/async bridging. |
| **M4.3** | React Genie Frontend (5 pages, 10 components) | **PARTIAL** | All 5 pages & 10 components exist and `tsc -b && vite build` passes; lacks conversation reload persistence, profile settings modal, and live E2E browser verification against running servers. |
| **M5.1** | Mandatory safety rules (allergens, diet, confirmation, >₹2,000, injection, ownership) | **PASSED** | Enforced centrally in `core/validators/guardrails.py` and `core/services/order_service.py`; 15/15 adversarial tests pass. |
| **M6.1** | Automated evaluation (>= 25 intents, real backend state, README) | **PARTIAL** | `evaluation/run_evals.py` ran 40 deterministic intents (100%) + 15 adversarial tests (100%) + 1 live Gemini smoke test (100%) + 3 partial live Gemini intents before hitting the 20 RPD Free Tier quota. Root `README.md` not yet created. |
| **P9/10** | Deployment configs & full documentation (`README.md`, `API_CONTRACTS.md`) | **FAILED** | Phase 9 & 10 not yet executed: missing `README.md`, `docs/API_CONTRACTS.md`, backend/MCP/frontend Dockerfiles & deployment configs. |

---

## 2. Classified Issues

### CRITICAL

1. **Production `GenieAgent` bypasses `MCPToolExecutor`**
   - **Affected**: `backend/apps/chat/views.py`, `backend/agent/genie.py`, `backend/agent/tool_executor.py`
   - **Evidence**: `ChatView.post()` instantiates `GenieAgent()` without a `tool_executor`, so `GenieAgent.__init__` defaults to `DirectServiceToolExecutor`.
   - **Why it matters**: Violates the mandatory architecture (`React -> Genie -> MCP Client -> Remote MCP Server -> Shared Services`).
   - **Fix**: Pass the user's `Bearer` token from `ChatView.post()` into `MCPToolExecutor(bearer_token=...)` (configurable via `GENIE_USE_MCP=True` by default, with `DirectServiceToolExecutor` only for unit tests/offline evals). Ensure `MCPToolExecutor` cleanly handles async execution and supports cart updates.
   - **Verification**: Integration test calling `ChatView` / `GenieAgent` with `MCPToolExecutor` against a live `/mcp` server.

2. **Background Order Simulator never starts in running Django server**
   - **Affected**: `backend/simulator/order_simulator.py`, `backend/apps/orders/`
   - **Evidence**: `start_background_simulator` is defined in `order_simulator.py` but never invoked in `OrdersConfig.ready()` or a standalone worker command.
   - **Why it matters**: Orders placed via UI or MCP remain `PLACED` indefinitely in production.
   - **Fix**: Add `OrdersConfig` in `backend/apps/orders/apps.py` to start the background simulator when running as a server (skipping during `migrate`/`test`/`import_dataset`), plus a `manage.py run_simulator` command for dedicated worker deployments.
   - **Verification**: Test `OrdersConfig` / `advance_orders_once` and live server order progression.

### HIGH

3. **`GenieAgent` does not invalidate `active_preview` when cart-mutating tools execute**
   - **Affected**: `backend/agent/genie.py`
   - **Evidence**: `active_preview` is only updated on `preview_order` and cleared on `place_order`, not cleared when `add_to_cart` or `update_cart_item` succeeds.
   - **Why it matters**: If a user previews ₹1,500, modifies the cart to ₹2,200, and says "confirm", `GenieAgent` still holds the stale `active_preview` in system prompt context.
   - **Fix**: Clear `active_preview = None` and `had_prior_preview = False` whenever `add_to_cart` or `update_cart_item` succeeds.
   - **Verification**: Add regression test in `test_agent.py` for preview -> cart change -> confirm rejected -> re-preview -> confirm succeeded.

4. **Missing `docs/API_CONTRACTS.md` and root `README.md`**
   - **Affected**: `docs/API_CONTRACTS.md`, `README.md`
   - **Evidence**: Neither file exists yet.
   - **Why it matters**: Mandatory Phase 10 deliverables and external MCP client connection documentation.
   - **Fix**: Create comprehensive `docs/API_CONTRACTS.md` and `README.md` matching actual verified endpoints, schemas, and evaluation metrics.

5. **Production deployment configuration & security hardening incomplete**
   - **Affected**: `backend/config/settings.py`, `docker-compose.yml`, Dockerfiles, `render.yaml` / `vercel.json`
   - **Evidence**: No `Dockerfile`s for Django/MCP/Frontend, no `LOGGING` configuration, and `DEBUG` defaults to `True` without production `SECURE_*` headers when `DEBUG=False`.
   - **Fix**: Add production logging (redacting auth headers/secrets), production security headers when `DEBUG=False`, `backend/Dockerfile`, `backend/Dockerfile.mcp`, `frontend/Dockerfile`, `render.yaml`, and `frontend/vercel.json`.

### MEDIUM

6. **Frontend lacks conversation reload persistence & profile/dietary editor**
   - **Affected**: `frontend/src/store/useAppStore.ts`, `frontend/src/pages/GenieChatPage.tsx`, `frontend/src/components/Navbar.tsx`
   - **Evidence**: Refreshing the page loses `conversationId` and `messages` in Zustand even though `GET /api/chat/` persists them in MongoDB; users cannot view/edit diet/allergens/address in UI.
   - **Fix**: Persist `tg_conversation_id` in `localStorage` and hydrate from `GET /api/chat/<id>/` on load, plus add a Profile modal in `Navbar` wired to `PATCH /api/auth/me`.

7. **Concurrent multi-user MCP isolation not explicitly tested**
   - **Affected**: `backend/tests/test_mcp.py`
   - **Evidence**: `test_mcp.py` tested User A then User B sequentially, not concurrently via `asyncio.gather`.
   - **Why it matters**: Verifies `ContextVar` in `BearerAuthMiddleware` never leaks between overlapping async requests.
   - **Fix**: Add concurrent multi-user MCP test using `asyncio.gather` in `test_mcp.py`.

8. **22 `ruff` `E501` line-length warnings in `backend/`**
   - **Affected**: `backend/agent/genie.py`, `backend/agent/prompts.py`, `backend/core/validators/guardrails.py`, `backend/mcp_server/tools/commerce_tools.py`, `backend/tests/test_agent.py`
   - **Fix**: Wrap long lines so `ruff check` passes with 0 errors.

### LOW

9. **Live Gemini 25-intent evaluation blocked by Free Tier 20 RPD quota**
   - **Affected**: `evaluation/results/report.json`
   - **Evidence**: Google AI Studio Free Tier key returned `429 RESOURCE_EXHAUSTED` (`limit: 20` RPD on `gemini-3-flash`).
   - **Fix**: Document exact live Gemini results separately from deterministic results in `README.md` and `FINAL_COMPLETION_REPORT.md`.
