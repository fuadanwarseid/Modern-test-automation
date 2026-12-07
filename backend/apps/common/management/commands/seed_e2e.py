import json
import re

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from tests.fixtures import REPORT_DATE, TEST_PASSWORD, create_worksite


class Command(BaseCommand):
    help = "Seed or reset the disposable WCPMS Playwright database."

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--namespace")
        mode.add_argument("--reset", action="store_true")

    def handle(self, *, namespace, reset, **options):
        from django.conf import settings

        if settings.SETTINGS_MODULE != "config.settings.test" or connection.settings_dict["NAME"] != "wcpms_e2e":
            raise CommandError("seed_e2e requires config.settings.test and the disposable wcpms_e2e database.")

        if reset:
            call_command("flush", interactive=False, verbosity=0)
            return

        if not re.fullmatch(r"e2e-[a-z0-9]{12}", namespace):
            raise CommandError("Use a namespace such as e2e-a1b2c3d4e5f6.")
        with transaction.atomic():
            site = create_worksite(namespace, approved=True)
        self.stdout.write(json.dumps({
            "projectId": site.project.pk,
            "materialId": site.material.pk,
            "materialName": site.material.name,
            "engineerEmail": site.engineer.email,
            "financeEmail": site.finance.email,
            "password": TEST_PASSWORD,
            "date": REPORT_DATE.isoformat(),
        }))
