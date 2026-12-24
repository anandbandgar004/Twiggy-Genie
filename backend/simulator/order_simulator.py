"""Background order lifecycle simulator (independent of browser sessions)."""

import threading
from datetime import datetime, timedelta, timezone

from core.repositories.order_repo import OrderRepository
from core.services.order_service import ORDER_LIFECYCLE
from pymongo.database import Database

ACTIVE_SIMULATION_STATUSES = ORDER_LIFECYCLE[:-1]  # PLACED .. OUT_FOR_DELIVERY
NEXT_STATUS = {ORDER_LIFECYCLE[i]: ORDER_LIFECYCLE[i + 1] for i in range(len(ORDER_LIFECYCLE) - 1)}

_simulator_thread: threading.Thread | None = None
_stop_event = threading.Event()


def advance_orders_once(
    step_seconds: int = 15,
    db: Database | None = None,
) -> list[dict]:
    """Advance active orders whose updated_at is older than step_seconds."""
    repo = OrderRepository(db)
    active = repo.find_active_orders(ACTIVE_SIMULATION_STATUSES)
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=step_seconds)
    advanced: list[dict] = []

    for order in active:
        updated_at = order.get("updated_at") or order.get("created_at")
        if updated_at is None:
            continue
        if updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=timezone.utc)
        if updated_at <= cutoff:
            cur_status = order["status"]
            nxt = NEXT_STATUS.get(cur_status)
            if nxt:
                res = repo.update_status(order["order_id"], cur_status, nxt)
                if res:
                    advanced.append(res)
    return advanced


def start_background_simulator(poll_interval_seconds: int = 5, step_seconds: int = 15) -> None:
    """Start a daemon thread that advances order statuses in the background."""
    global _simulator_thread
    if _simulator_thread is not None and _simulator_thread.is_alive():
        return

    _stop_event.clear()

    def _run():
        while not _stop_event.is_set():
            try:
                advance_orders_once(step_seconds=step_seconds)
            except Exception:
                pass
            _stop_event.wait(poll_interval_seconds)

    _simulator_thread = threading.Thread(target=_run, daemon=True, name="order-simulator")
    _simulator_thread.start()


def stop_background_simulator() -> None:
    _stop_event.set()
