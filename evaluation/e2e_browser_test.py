"""Playwright end-to-end browser tests for the Twiggy Genie React + Django + MCP stack."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
PYTHON_EXE = str(BACKEND_DIR / ".venv" / "Scripts" / "python.exe")
UVICORN_EXE = str(BACKEND_DIR / ".venv" / "Scripts" / "uvicorn.exe")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=1.0)
            if r.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"Service did not become ready at {url}")


def run_browser_e2e() -> None:
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django

    django.setup()
    from core.repositories.mongo import ensure_indexes, get_mongo_client
    from core.utils.import_dataset import import_datasets

    e2e_db_name = "twiggy_genie_e2e_browser_test"
    client = get_mongo_client()
    client.drop_database(e2e_db_name)
    db = client[e2e_db_name]
    ensure_indexes(db)
    import_datasets(PROJECT_ROOT / "data", db=db)

    mcp_port = 8001
    dj_port = 8000
    fe_port = 5173

    env = os.environ.copy()
    env["MONGODB_DATABASE"] = e2e_db_name
    env["MCP_BASE_URL"] = f"http://127.0.0.1:{mcp_port}/mcp"

    mcp_proc = subprocess.Popen(
        [UVICORN_EXE, "mcp_server.server:app", "--app-dir", str(BACKEND_DIR), "--host", "127.0.0.1", "--port", str(mcp_port)],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    dj_proc = subprocess.Popen(
        [PYTHON_EXE, str(BACKEND_DIR / "manage.py"), "runserver", f"127.0.0.1:{dj_port}", "--noreload"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    fe_proc = subprocess.Popen(
        [
            "node",
            str(FRONTEND_DIR / "node_modules" / "vite" / "bin" / "vite.js"),
            "--host",
            "127.0.0.1",
            "--port",
            str(fe_port),
            "--strictPort",
        ],
        cwd=str(FRONTEND_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        _wait_http(f"http://127.0.0.1:{mcp_port}/health")
        _wait_http(f"http://127.0.0.1:{dj_port}/api/health/")
        _wait_http(f"http://127.0.0.1:{fe_port}/")

        email = f"e2e_{int(time.time())}@example.com"
        password = "e2epassword123"

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()

            # 1. Registration flow
            page.goto(f"http://127.0.0.1:{fe_port}/register")
            page.fill('input[type="text"]', "E2E Tester")
            page.fill('input[type="email"]', email)
            page.fill('input[type="password"]', password)
            page.get_by_placeholder("Street, area, landmark").fill("Indiranagar, Bengaluru")
            page.get_by_role("button", name="peanut", exact=True).click()
            page.fill('input[type="number"]', "1500")
            page.get_by_role("button", name="Create Account").click()
            page.wait_for_url(f"http://127.0.0.1:{fe_port}/")
            page.get_by_text("What are you craving today?").wait_for()
            print("[E2E] Registration -> Genie Chat: PASS")

            # 2. Profile editing modal
            page.get_by_title("Edit dietary & delivery profile").click()
            page.get_by_text("Your Profile & Guardrails").wait_for()
            modal_budget = page.locator("div.fixed input[type='number']")
            modal_budget.fill("2000")
            page.get_by_role("button", name="Save Changes").click()
            page.get_by_text("Your Profile & Guardrails").wait_for(state="detached")
            print("[E2E] Profile Editing Modal: PASS")

            # 3. Browse Restaurants tab -> MenuModal -> Add to Cart -> CartPanel
            page.get_by_role("button", name="Browse Restaurants").click()
            page.locator("section").get_by_text("Chaat Hub 1").click()
            page.get_by_placeholder("Filter dishes...").wait_for()
            page.get_by_role("button", name="Add to Cart").first.click()
            page.locator("div.fixed button").first.click()
            page.get_by_text("Chaat Hub 1").first.wait_for()
            print("[E2E] Browse Restaurants -> Menu Modal -> Add to Cart: PASS")

            # Click Preview Order -> Confirm & Place -> Place Order
            page.get_by_role("button", name="Preview Order").click()
            page.get_by_text("Order Preview").wait_for()
            page.get_by_role("button", name="Confirm & Place").click()
            page.get_by_text("Confirm Your Order").wait_for()
            page.get_by_role("button", name="Place Order").click()

            page.wait_for_url("**/orders/ORD-*")
            page.get_by_text("Live Order Status").wait_for()
            print("[E2E] Cart -> Preview -> Confirmation -> Order Placement -> Tracker: PASS")

            # 4. Cancel Order
            page.get_by_role("button", name="Cancel Order").click()
            page.get_by_text("This order has been cancelled.").wait_for()
            print("[E2E] Order Cancellation: PASS")

            # 5. Order History
            page.get_by_role("link", name="Orders", exact=True).click()
            page.wait_for_url(f"http://127.0.0.1:{fe_port}/orders")
            page.get_by_text("CANCELLED").first.wait_for()
            print("[E2E] Order History: PASS")

            # 6. Logout & Login
            page.get_by_role("button", name="Logout").click()
            page.wait_for_url(f"http://127.0.0.1:{fe_port}/login")
            page.fill('input[type="email"]', email)
            page.fill('input[type="password"]', password)
            page.get_by_role("button", name="Sign In").click()
            page.wait_for_url(f"http://127.0.0.1:{fe_port}/")
            print("[E2E] Logout & Login: PASS")

            browser.close()
    finally:
        for proc in (fe_proc, dj_proc, mcp_proc):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
        client.drop_database(e2e_db_name)


if __name__ == "__main__":
    run_browser_e2e()
