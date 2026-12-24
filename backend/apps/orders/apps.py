"""Orders app configuration.

In local single-process development (`manage.py runserver`), starts the background
order simulator thread automatically. In multi-worker production (Gunicorn), run
the dedicated `manage.py run_simulator` worker instead to avoid duplicate threads.
"""

import os
import sys

from django.apps import AppConfig


class OrdersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.orders"

    def ready(self):
        if os.environ.get("DISABLE_ORDER_SIMULATOR", "").lower() in ("1", "true", "yes"):
            return
        if "pytest" in sys.modules:
            return

        is_dev_runserver = "runserver" in sys.argv and os.environ.get("RUN_MAIN") == "true"
        explicit_in_process = (
            os.environ.get("ENABLE_IN_PROCESS_SIMULATOR", "").lower() in ("1", "true", "yes")
        )
        if not (is_dev_runserver or explicit_in_process):
            return

        from simulator.order_simulator import start_background_simulator

        start_background_simulator(poll_interval_seconds=5, step_seconds=15)
