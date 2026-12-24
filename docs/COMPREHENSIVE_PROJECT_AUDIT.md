# Comprehensive Project Audit — Twiggy Genie

**Audit Date**: 2026-12-24  
**Scope**: Full-stack source-code and runtime audit of `backend/`, `mcp_server/`, `agent/`, `simulator/`, `frontend/`, `evaluation/`, `render.yaml`, `docker-compose.yml`, and `docs/`.

---

## 1. Final Audit Findings Classification & Resolution Status

| # | Audit Finding | Classification | Severity | Evidence & Resolution |
|---|---|---|---|---|
| **1** | `MCPToolExecutor` fell back to `DirectServiceToolExecutor` for `update_cart_item` (`quantity=0`) | **CONFIRMED** (Fixed) | CRITICAL | Inspected `backend/agent/tool_executor.py`: `quantity <= 0` called `self._fallback_direct.execute(...)`. Fixed by adding `set_quantity=True` + `quantity=0` removal support in `cart_service.add_to_cart` and `commerce_tools.add_to_cart`, routing all `update_cart_item` calls through `/mcp`, and removing `_fallback_direct` from `MCPToolExecutor`. Verified in `test_mcp.py`. |
| **2** | `render.yaml` missing `DJANGO_ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` | **CONFIRMED** (Fixed) | HIGH | Inspected `render.yaml` and `backend/config/settings.py`. Added `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `MCP_ALLOWED_HOSTS` to `render.yaml` and `.env.example`, plus automatic `RENDER_EXTERNAL_HOSTNAME` support in `settings.py`. |
| **3** | Multi-worker Gunicorn started duplicate in-process simulator threads | **CONFIRMED** (Fixed) | CRITICAL | Inspected `backend/apps/orders/apps.py`, `backend/Dockerfile`, and `render.yaml`: Gunicorn `--workers 2` would start a simulator thread per worker. Fixed by restricting `OrdersConfig.ready()` to local `runserver` (unless `ENABLE_IN_PROCESS_SIMULATOR=True`) and adding a dedicated `twiggy-genie-simulator` worker running `manage.py run_simulator` in `render.yaml` and `docker-compose.yml`. |
| **4** | MCP DNS rebinding protection explicitly disabled in `server.py` | **CONFIRMED** (Fixed) | HIGH | Inspected `backend/mcp_server/server.py`: `enable_dns_rebinding_protection=False`. Enabled `enable_dns_rebinding_protection=True` by default with configurable `MCP_ALLOWED_HOSTS`, `MCP_ALLOWED_ORIGINS`, and `RENDER_EXTERNAL_HOSTNAME`. Verified rejection (`421`) of untrusted `Host` headers in `test_mcp_dns_rebinding_protection_rejects_untrusted_host`. |
| **5** | Documentation inconsistency between audit report and completion report | **CONFIRMED** (Fixed) | MEDIUM | Reconciled `COMPREHENSIVE_PROJECT_AUDIT.md`, `FINAL_COMPLETION_REPORT.md`, `README.md`, and `DEVELOPMENT_LOG.md` so all documents reflect the exact current codebase and verified test evidence. |
| **6** | Live Gemini 25-intent evaluation blocked by Free Tier 20 RPD quota | **CONFIRMED** (Documented) | LOW | `gemini-3.1-flash-lite-preview` passed 1/1 live intent (6 tool calls, 20,542 in / 241 out tokens, $0.003226) and `gemini-3-flash-preview` passed Intents 2–4 before hitting the 20 RPD Free Tier quota. Deterministic 40/40 + adversarial 15/15 kept strictly separate. |
| **7** | Frontend lacked automated browser E2E tests | **CONFIRMED** (Fixed) | HIGH | Added Playwright Chromium E2E test suite (`evaluation/e2e_browser_test.py`) covering registration, profile modal, cart reload, preview, confirmation dialog, order placement, tracker, cancellation, order history, logout, and login. |
| **8** | Additional security & reliability checks | **NOT AN ISSUE** (Verified) | — | Confirmed via `test_commerce.py` (7/7), `test_auth.py` (9/9), `test_mcp.py` (5/5), `test_agent.py` (5/5), and `evaluation/test_cases.py` (15/15): confirmation replay/expiry/cart-change/price-change/ownership blocking, >₹2,000 re-confirmation, concurrent MCP `ContextVar` isolation, and secret-free logging. |

---

## 2. Requirement-by-Requirement Verification Matrix

| Req | Requirement | Status | Verification Category |
|---|---|---|---|
| **M1.1–M1.4** | Auth, JWT, bcrypt, profiles, `POST /api/eval/token` | **PASSED** | Automated backend tests (`test_auth.py`) + Browser E2E |
| **M2.1–M2.7** | Search, menu, cart, ETA, preview, place, track, cancel, simulator | **PASSED** | Automated backend tests (`test_commerce.py`) + Browser E2E |
| **M3.1–M3.2** | Remote `/mcp` Streamable HTTP, 8 tools, Bearer auth, DNS rebinding protection | **PASSED** | Independent MCP client tests (`test_mcp.py`) |
| **M4.1–M4.2** | Genie AI Agent using `MCPToolExecutor`, multi-turn, confirmation gate | **PASSED** | Automated agent/MCP tests (`test_agent.py`, `test_mcp.py`) + partial live Gemini |
| **M4.3** | React Genie Frontend (5 pages, 10 components, persistence, profile modal) | **PASSED** | Vite/TSC build + Playwright Browser E2E |
| **M5.1–M5.4** | Allergens, diet, confirmation, >₹2,000, injection, ownership | **PASSED** | 15/15 Adversarial Security Suite + `test_commerce.py` |
| **M6.1** | Automated eval (>= 25 intents, real backend state) | **PARTIAL** | 40/40 deterministic + 15/15 adversarial passed; full 25+ live Gemini run requires higher API quota |
| **P9** | Cloud deployment | **NOT VERIFIED** | Deployment manifests ready (`render.yaml`, `docker-compose.yml`, `vercel.json`); live cloud URLs not yet deployed |
