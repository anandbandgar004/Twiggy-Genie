"""Standalone Django management command to run the background order simulator."""

import time

from django.core.management.base import BaseCommand

from simulator.order_simulator import advance_orders_once


class Command(BaseCommand):
    help = "Run the Twiggy Genie background order lifecycle simulator loop."

    def add_arguments(self, parser):
        parser.add_argument("--interval", type=int, default=5, help="Poll interval in seconds")
        parser.add_argument("--step", type=int, default=15, help="Seconds per status transition")

    def handle(self, *args, **options):
        interval = options["interval"]
        step = options["step"]
        self.stdout.write(f"Starting order simulator (interval={interval}s, step={step}s)...")
        try:
            while True:
                advanced = advance_orders_once(step_seconds=step)
                for order in advanced:
                    self.stdout.write(f"Order {order['order_id']} -> {order['status']}")
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write("Order simulator stopped.")
