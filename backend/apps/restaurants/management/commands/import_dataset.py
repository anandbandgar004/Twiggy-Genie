"""Django management command to idempotently import restaurants and dishes."""

import json
from pathlib import Path

from core.utils.import_dataset import import_datasets
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Idempotently import restaurants.json and dishes.json into MongoDB."

    def add_arguments(self, parser):
        parser.add_argument(
            "--data-dir",
            type=str,
            default=str(Path(settings.PROJECT_ROOT) / "data"),
            help="Directory containing restaurants.json and dishes.json",
        )

    def handle(self, *args, **options):
        report = import_datasets(options["data_dir"])
        self.stdout.write(json.dumps(report, indent=2))
