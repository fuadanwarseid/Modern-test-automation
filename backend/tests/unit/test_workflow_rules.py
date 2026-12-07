from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from apps.budget.serializers import ExpenseSerializer
from apps.materials.models import Material
from apps.projects.serializers import ProgressUpdateSerializer
from tests.fixtures import REPORT_DATE


class ProgressRulesTests(SimpleTestCase):
    def test_percent_limits_are_inclusive(self):
        field = ProgressUpdateSerializer().fields["percent_complete"]
        for value in ("0.00", "40.00", "100.00"):
            with self.subTest(value=value):
                self.assertEqual(field.run_validation(value), Decimal(value))
        for value in ("-0.01", "100.01"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                field.run_validation(value)

    def test_report_date_rejects_dates_after_today(self):
        serializer = ProgressUpdateSerializer()
        with patch("apps.projects.serializers.timezone.localdate", return_value=REPORT_DATE):
            self.assertEqual(serializer.validate_report_date(REPORT_DATE), REPORT_DATE)
            with self.assertRaises(ValidationError):
                serializer.validate_report_date(REPORT_DATE + timedelta(days=1))


class MaterialRulesTests(SimpleTestCase):
    def test_only_balances_strictly_below_threshold_are_low(self):
        for balance, expected in (("4.99", True), ("5.00", False), ("5.01", False)):
            with self.subTest(balance=balance):
                material = Material(balance=Decimal(balance), min_threshold=Decimal("5.00"))
                self.assertIs(material.is_below_threshold, expected)


class ExpenseRulesTests(SimpleTestCase):
    def test_amount_validation_keeps_decimal_precision(self):
        serializer = ExpenseSerializer()
        self.assertEqual(serializer.validate_amount(Decimal("18.35")), Decimal("18.35"))
        for amount in (Decimal("-0.01"), Decimal("18.351")):
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                serializer.validate_amount(amount)
