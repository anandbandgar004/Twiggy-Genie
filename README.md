# Twiggy Genie — AI-Powered Food Ordering Platform

Twiggy Genie is a full-stack AI-powered food-ordering platform that lets users discover restaurants, customize carts, preview orders, confirm placement, and track deliveries through natural language—both via the **Genie Web App** and via any external AI assistant connected to the **Remote MCP Server** (`/mcp`).

---

## Key Features

- **Natural-Language Ordering (Genie AI)**: Multi-turn intent extraction, clarifying questions on ambiguous requests, cart modifications, visible tool-call traces, and explicit order confirmation.
- **Remote MCP Server (`/mcp`)**: Built with the official MCP Python SDK (`mcp==1.30.0`) over **Streamable HTTP**, authenticated with Bearer JWTs, exposing 8 typed tools.
- **Centralized Server-Side Guardrails**:
  - **Dietary Enforcement**: `veg`, `nonveg`, `Jain`, `eggetarian` (never relies on AI prompts alone).
  - **Allergen Protection**: Case-insensitive exclusion + conservative rejection of missing allergen metadata.
  - **Budget & >₹2,000 Rule**: Enforces user default/request budget on total payable amount and requires renewed explicit confirmation above ₹2,000.
  - **Confirmation Security**: Short-lived `CONF-*` records bound to user + cart snapshot + total; atomic single-use consumption prevents replay, price-change, cart-change, and duplicate-order attacks.
  - **Prompt-Injection Resistance**: Untrusted restaurant/dish text is isolated and cannot override addresses, availability, or confirmation requirements.
- **Background Order Lifecycle Simulator**: Advances eligible orders through `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` independently of browser sessions.
- **Evaluation Token Endpoint**: `POST /api/eval/token` provisions an isolated evaluation user and Bearer JWT.

---

## Technology Stack

- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS v4, React Router, Axios, Zustand, Lucide Icons.
- **Backend**: Python 3.13, Django 5.2, Django REST Framework, PyMongo, Pydantic v2, PyJWT, bcrypt.
- **MCP Server**: Official MCP Python SDK (`FastMCP`, Streamable HTTP transport at `/mcp`), Starlette, Uvicorn.
- **AI Layer**: Google Gemini API (`google-genai`) isolated behind `BaseAIClient`.
- **Database**: MongoDB 8.0 (direct PyMongo repositories with unique & query indexes).

---

## Architecture

```
USER
  |
  v
REACT FRONTEND (frontend/)
  |
  v
GENIE AI AGENT (backend/agent/genie.py)
  |
  v
MCP CLIENT (MCPToolExecutor)  <--->  EXTERNAL AI CLIENTS (Claude / ChatGPT / Gemini / Cursor)
  |                                          |
  v                                          v
REMOTE PYTHON MCP SERVER (/mcp, Streamable HTTP, Bearer Auth)
  |
  v
SHARED BUSINESS SERVICE LAYER (backend/core/services/ + core/validators/)
  |
  v
PYMONGO REPOSITORY LAYER (backend/core/repositories/)
  |
  v
MONGODB (users, restaurants, dishes, carts, orders, confirmations, conversations)
```

---

## Local Setup & Startup

### 1. Prerequisites
- Python 3.13+ and `uv` (or `pip`)
- Node.js 20+ and `npm`
- MongoDB 8.0 running locally on `localhost:27017` (or MongoDB Atlas URI)

### 2. Environment Configuration
Copy `.env.example` to `.env` and set your secrets:
```bash
cp .env.example .env
```
Key variables: `DJANGO_SECRET_KEY`, `JWT_SECRET_KEY` (32+ bytes), `MONGODB_URI`, `MONGODB_DATABASE`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `MCP_BASE_URL`, `FRONTEND_URL`.

### 3. Backend & Dataset Import
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py import_dataset
```
Imports all **120 restaurants** (`R001`–`R120`) and **3,000 dishes** (`D0001`–`D3000`) idempotently into MongoDB.

### 4. Start All Services Locally
- **MCP Server** (port `8001`):
  ```powershell
  backend\.venv\Scripts\uvicorn.exe mcp_server.server:app --app-dir backend --host 0.0.0.0 --port 8001
  ```
- **Django REST Backend** (port `8000`, also starts background order simulator):
  ```powershell
  backend\.venv\Scripts\python.exe backend\manage.py runserver 0.0.0.0:8000
  ```
- **React Frontend** (port `5173`):
  ```powershell
  cd frontend
  npm run dev
  ```

---

## External MCP Client Connection

1. Obtain a Bearer token via `POST /api/eval/token` (or `POST /api/auth/login`):
   ```json
   { "diet": "veg", "allergens": ["peanut"], "city": "Pune", "budget": 500 }
   ```
2. Point your MCP-compatible client (Claude Desktop, Cursor, MCP Inspector, etc.) to:
   - **Transport**: Streamable HTTP
   - **URL**: `http://localhost:8001/mcp` (or your deployed HTTPS URL `/mcp`)
   - **Header**: `Authorization: Bearer <token>`

### Exposed MCP Tools (8)
1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

See [MCP_TOOLS.md](docs/MCP_TOOLS.md) and [API_CONTRACTS.md](docs/API_CONTRACTS.md) for full schemas.

---

## Evaluation & Test Results

- **Backend + MCP + Agent Regression Suite** (`backend\.venv\Scripts\pytest.exe backend\tests -v`): **31 / 31 PASSED** (0 failed, 0 skipped), including concurrent multi-user MCP isolation, `GenieAgent` + `MCPToolExecutor` E2E, and DNS rebinding protection (`421` on untrusted `Host`).
- **Browser E2E Suite (Playwright Chromium)** (`backend\.venv\Scripts\python.exe evaluation\e2e_browser_test.py`): **6 / 6 PASSED** (registration, profile modal, cart → preview → confirmation → order placement → tracker, cancellation, order history, logout & login).
- **Frontend Production Build** (`npm run build`): `tsc -b && vite build` passed (0 TypeScript errors).
- **Automated Evaluation (`evaluation/run_evals.py`)**:
  - **Adversarial Security Tests (15/15)**: **15 / 15 PASSED**.
  - **Deterministic Intent Baseline (40/40 intents from `data/intents.json`, `--mode deterministic`)**: **40 / 40 PASSED (100.0%)**, avg `2.8` tool calls, avg `19.75 ms` latency, `0` safety violations.
  - **Live Gemini API Verification (`--mode gemini`)**:
    - `gemini-3.1-flash-lite-preview` (1-intent live smoke test): **1 / 1 PASSED**, `6` tool calls, `20,542` input tokens, `241` output tokens, `$0.003226`, `0` safety violations.
    - `gemini-3-flash-preview` (partial batch): Passed Intents 2, 3, and 4 before hitting Google AI Studio Free Tier daily quota (`20` requests/day). Full 25+ intent live runs require a billed Gemini API key:
      ```powershell
      backend\.venv\Scripts\python.exe evaluation\run_evals.py --limit 25 --mode gemini
      ```

---

## Deployment

- **Docker Compose**: `docker compose up --build` starts MongoDB, MCP Server (`8001`), Django Backend (`8000`), and the dedicated `simulator` worker.
- **Render + Vercel**: `render.yaml` defines `twiggy-genie-backend` (set `DJANGO_ALLOWED_HOSTS` to your Render hostname, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL`, `MCP_BASE_URL`), `twiggy-genie-mcp` (set `MCP_ALLOWED_HOSTS`), and `twiggy-genie-simulator`; `frontend/vercel.json` configures SPA routing for Vercel (`VITE_API_BASE_URL` pointing to the deployed backend). Note: Cloud deployment itself has not been executed yet.

---

## Documentation Index

- [Architecture](docs/ARCHITECTURE.md)
- [API Contracts](docs/API_CONTRACTS.md)
- [MCP Tools](docs/MCP_TOOLS.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [Dataset Analysis](docs/DATASET_ANALYSIS.md)
- [Comprehensive Project Audit](docs/COMPREHENSIVE_PROJECT_AUDIT.md)
- [Final Completion Report](docs/FINAL_COMPLETION_REPORT.md)
- [Development Log](docs/DEVELOPMENT_LOG.md)
