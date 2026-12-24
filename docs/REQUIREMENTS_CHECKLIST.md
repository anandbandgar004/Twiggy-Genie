# Requirements Traceability Checklist

| Req ID | Requirement | Planned Component / File | Planned Test | Status | Notes |
|---|---|---|---|---|---|
| M1.1 | User registration & login (JWT + bcrypt/argon2) | `backend/apps/accounts/`, `backend/core/authentication/` | `backend/tests/test_auth.py` | Planned | Phase 3 |
| M1.2 | User profile (city, address, coords, diet, allergens, default_budget) | `backend/apps/accounts/`, `backend/core/services/user_service.py` | `backend/tests/test_auth.py` | Planned | Phase 3 |
| M1.3 | Supported diets: `veg`, `nonveg`, `Jain`, `eggetarian` | `backend/core/validators/guardrails.py` | `backend/tests/test_guardrails.py` | Planned | Accept `Jain` and `jain` |
| M1.4 | `POST /api/eval/token` creating fresh eval user + Bearer JWT | `backend/apps/evaluations/views.py`, `core/authentication/` | `backend/tests/test_eval_token.py` | Planned | Phase 3 |
| M2.1 | Search restaurants (city, cuisine, rating, is_open, price, ETA) | `backend/core/services/restaurant_service.py` | `backend/tests/test_commerce.py` | Planned | Phase 4 |
| M2.2 | Retrieve restaurant menus with dietary/allergen/spice/price filters | `backend/core/services/menu_service.py` | `backend/tests/test_commerce.py` | Planned | Phase 4 |
| M2.3 | Cart management (add, update, remove, view, clear, single-restaurant) | `backend/core/services/cart_service.py` | `backend/tests/test_commerce.py` | Planned | Phase 4 |
| M2.4 | Haversine ETA (`prep_minutes + travel_time`) | `backend/core/services/eta_service.py` | `backend/tests/test_eta.py` | Planned | Phase 4 |
| M2.5 | Order preview, confirmation ID, placement, tracking, cancellation | `backend/core/services/order_service.py` | `backend/tests/test_orders.py` | Planned | Phase 4 |
| M2.6 | Order lifecycle simulator (`PLACED -> ... -> DELIVERED`) | `backend/simulator/order_simulator.py` | `backend/tests/test_simulator.py` | Planned | Phase 4 |
| M2.7 | Closed restaurants (`is_open=false`) must not accept orders | `backend/core/validators/guardrails.py` | `backend/tests/test_orders.py` | Planned | Phase 4 |
| M3.1 | Remote MCP server at `/mcp` (Python SDK, Streamable HTTP) | `backend/mcp_server/server.py` | `backend/tests/test_mcp.py` | Planned | Phase 5 |
| M3.2 | 8 typed MCP tools with Bearer auth | `backend/mcp_server/tools/`, `schemas.py`, `auth.py` | `backend/tests/test_mcp.py` | Planned | Phase 5 |
| M4.1 | Genie AI agent (Gemini, multi-turn, clarifications, tool trace) | `backend/agent/` | `backend/tests/test_agent.py` | Planned | Phase 6 |
| M4.2 | React Genie frontend (Register, Login, Chat, Orders, Order Detail) | `frontend/src/` | Frontend build & E2E checks | Planned | Phase 7 |
| M5.1 | Allergen & dietary enforcement in backend | `backend/core/validators/guardrails.py` | `evaluation/test_cases.py` | Planned | Phase 4 & 8 |
| M5.2 | Explicit confirmation + >₹2,000 re-confirmation | `backend/core/services/order_service.py`, `backend/agent/` | `backend/tests/test_orders.py` | Planned | Phase 4, 6, 8 |
| M5.3 | Prompt-injection resistance | `backend/agent/prompts.py`, `backend/core/services/` | `evaluation/test_cases.py` | Planned | Phase 6 & 8 |
| M5.4 | Strict user ownership isolation | `backend/core/services/`, `backend/core/repositories/` | `backend/tests/test_security.py` | Planned | Phase 3, 4, 5, 8 |
| M6.1 | Automated eval runner (>= 25 intents, real backend state checks) | `evaluation/run_evals.py`, `metrics.py` | `evaluation/results/report.json` | Planned | Phase 8 |
