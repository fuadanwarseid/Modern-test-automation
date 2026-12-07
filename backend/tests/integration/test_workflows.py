from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.budget.models import Expense
from apps.budget.services import record_expense
from apps.common.exceptions import BudgetConfirmationRequired, BusinessRuleError, TenantIsolationError
from apps.common.tenant_context import tenant_context
from apps.materials.models import MaterialMovement, MovementType
from apps.materials.services import record_movement
from apps.notifications.models import Notification
from apps.projects.models import ProgressUpdate
from apps.projects.services import record_progress
from tests.fixtures import REPORT_DATE, create_worksite


class WorkflowStateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.site = create_worksite("integration")

    def test_backdated_reports_do_not_overwrite_the_rollup(self):
        project = self.site.project
        engineer = self.site.engineer
        for percent, report_date in (("40.00", REPORT_DATE), ("20.00", REPORT_DATE - timedelta(days=1))):
            with tenant_context(engineer.tenant_id):
                record_progress(project=project, user=engineer, percent_complete=percent,
                                report_date=report_date, narrative="Fixture report")

        outsider = self.site.outsider
        with tenant_context(outsider.tenant_id), self.assertRaises(TenantIsolationError):
            record_progress(project=project, user=outsider, percent_complete="80.00",
                            report_date=REPORT_DATE, narrative="Outside the project")

        project.refresh_from_db()
        self.assertEqual(project.progress_percent, Decimal("40.00"))
        self.assertCountEqual(
            ProgressUpdate.all_objects.filter(project=project).values_list("percent_complete", flat=True),
            [Decimal("20.00"), Decimal("40.00")],
        )

    def test_stock_out_updates_balance_movement_and_alert_together(self):
        material = self.site.material
        engineer = self.site.engineer
        movement = {
            "material": material, "project": self.site.project,
            "movement_type": MovementType.STOCK_OUT, "user": engineer,
        }
        with tenant_context(engineer.tenant_id):
            with self.assertRaises(BusinessRuleError):
                record_movement(**movement, quantity="20.00")
            material.refresh_from_db()
            self.assertEqual(material.balance, Decimal("10.00"))
            self.assertFalse(MaterialMovement.objects.filter(material=material).exists())
            self.assertFalse(Notification.objects.filter(title="Low material stock").exists())

            record_movement(**movement, quantity="7.00")
            material.refresh_from_db()
            self.assertEqual(material.balance, Decimal("3.00"))
            stored = MaterialMovement.objects.get(material=material)
            self.assertEqual((stored.quantity, stored.project_id), (Decimal("7.00"), self.site.project.pk))

        self.assertEqual(
            list(Notification.all_objects.filter(title="Low material stock").values_list("tenant_id", flat=True)),
            [engineer.tenant_id],
        )

    def test_owner_expense_requires_approved_plan_and_explicit_confirmation(self):
        site = self.site
        expense = {"project": site.project, "amount": "1100.00", "expense_date": REPORT_DATE, "user": site.finance}
        with tenant_context(site.finance.tenant_id):
            with self.assertRaises(BusinessRuleError) as draft_error:
                record_expense(**expense)
            self.assertEqual(draft_error.exception.default_code, "business_rule_error")
            self.assertFalse(Expense.objects.filter(project=site.project).exists())

        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(site.finance)}")
        approval = api.post(f"/api/v1/budget/plans/{site.plan.pk}/approve/", {}, format="json")
        self.assertEqual(approval.status_code, 200, approval.data)
        site.plan.refresh_from_db()
        self.assertTrue(site.plan.is_approved)
        self.assertEqual(site.plan.approved_by_id, site.finance.pk)

        with tenant_context(site.finance.tenant_id):
            with self.assertRaises(BudgetConfirmationRequired):
                record_expense(**expense)
            self.assertFalse(Expense.objects.filter(project=site.project).exists())
            self.assertFalse(Notification.objects.filter(title="Budget exceeded").exists())

            record_expense(**expense, force=True)
            self.assertEqual(Expense.objects.filter(project=site.project).count(), 1)
            self.assertEqual(site.plan.total_spent, Decimal("1100.00"))
            self.assertEqual(site.plan.total_remaining, Decimal("-100.00"))
            self.assertTrue(Notification.objects.filter(title="Budget exceeded").exists())
