from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from apps.accounts.models import User
from apps.budget.models import BudgetPlan
from apps.materials.models import Material
from apps.projects.models import Project
from apps.tenants.models import Tenant

REPORT_DATE = date(2024, 5, 15)
TEST_PASSWORD = "WcpmsFixture-2024!"


@dataclass(frozen=True)
class Worksite:
    project: Project
    engineer: User
    outsider: User
    finance: User
    plan: BudgetPlan
    material: Material


def create_worksite(namespace, *, approved=False):
    owner = Tenant.objects.create(name=f"{namespace} Owner", tenant_type="client")
    builder = Tenant.objects.create(name=f"{namespace} Builder", tenant_type="contractor")
    foreign = Tenant.objects.create(name=f"{namespace} Other", tenant_type="contractor")

    def create_user(label, role, tenant):
        return User.objects.create_user(
            email=f"{namespace}-{label}@wcpms.test", password=TEST_PASSWORD,
            full_name=f"Fixture {label}", role=role, tenant=tenant,
        )

    engineer = create_user("engineer", "site_engineer", builder)
    outsider = create_user("outsider", "site_engineer", foreign)
    finance = create_user("finance", "finance_controller", owner)
    project = Project.all_objects.create(
        tenant=owner, contractor_tenant=builder, name=f"{namespace} Classroom build",
        start_date=date(2024, 5, 1), end_date=date(2024, 8, 31),
        status="in_progress", budget_total=Decimal("1000.00"),
    )
    plan = BudgetPlan.all_objects.create(
        tenant=owner, project=project, total_amount=Decimal("1000.00"), is_approved=approved,
    )
    material = Material.all_objects.create(
        tenant=builder, name="Fixture cement", unit="bag",
        balance=Decimal("10.00"), min_threshold=Decimal("5.00"),
    )
    return Worksite(project, engineer, outsider, finance, plan, material)
