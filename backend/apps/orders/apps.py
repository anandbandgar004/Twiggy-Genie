"""Orders app configuration that starts the background order simulator in server mode."""

import os
import sys

from django.apps import AppConfig


class OrdersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.orders"

    def ready(self):
        # Skip simulator during tests, migrations, management imports, or when explicitly disabled
        if os.environ.get("DISABLE_ORDER_SIMULATOR", "").lower() in ("1", "true", "yes"):
            return
        if "pytest" in sys.modules:
            return
        skip_cmds = {"migrate", "makemigrations", "import_dataset", "test", "check", "shell"}
        if any(cmd in sys.argv for cmd in skip_cmds):
            return
        # Avoid double-starting in Django's autoreloader parent process
        if "runserver" in sys.argv and os.environ.get("RUN_MAIN") != "true":
            return

        from simulator.order_simulator import start_background_simulator

        start_background_simulator(poll_interval_seconds=5, step_seconds=15)
