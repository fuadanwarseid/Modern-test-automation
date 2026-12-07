"""
Budget business services — expense recording with budget validation and
threshold alerting (FREQ-6, UC-03).
"""
from decimal import Decimal

from django.db import transaction

from apps.common.exceptions import BusinessRuleError, BudgetConfirmationRequired, TenantIsolationError

from .models import BudgetCategory, BudgetPlan, Expense


@transaction.atomic
def record_expense(*, project, amount, expense_date, description="", category=None,
                   user, force=False, instance=None):
    """Record an expense, validating it against the remaining category budget.

    UC-03 basic flow + A1: if the expense would exceed the category's
    remaining budget, it is rejected unless ``force=True`` (an explicit
    confirmation/escalation), in which case it is recorded and an over-budget
    alert is raised.
    """
    amount = Decimal(str(amount))
    if amount <= 0:
        raise BusinessRuleError(detail="Expense amount must be greater than zero.")
    from apps.projects.services import assert_project_visible
    assert_project_visible(user, project)
    if category and (category.tenant_id != user.tenant_id or category.plan.project_id != project.pk):
        raise TenantIsolationError(detail="The category must belong to your organisation and this project.")
    plan = BudgetPlan.objects.select_for_update().filter(project=project).first()
    if project.tenant_id == user.tenant_id and (plan is None or not plan.is_approved):
        raise BusinessRuleError(detail="Approve this project's budget plan before recording expenses.")

    previous = instance.amount if instance else Decimal("0")
    total_over = bool(plan and amount > plan.total_remaining + previous)

    over_budget = False
    if category is not None:
        category = BudgetCategory.objects.select_for_update().get(pk=category.pk)
        remaining = category.remaining + (previous if instance and instance.category_id == category.pk else 0)
        if amount > remaining and not force:
            raise BudgetConfirmationRequired(
                detail=(
                    f"This expense ({amount}) exceeds the remaining budget for "
                    f"'{category.name}' ({remaining}). Confirm to record it anyway."
                )
            )
        over_budget = amount > remaining

    if total_over and not force:
        raise BudgetConfirmationRequired(detail="This expense exceeds the remaining project budget. Confirm to record it anyway.")

    values = dict(
        tenant_id=user.tenant_id,
        project=project,
        category=category,
        amount=amount,
        expense_date=expense_date,
        description=description,
        recorded_by=user,
    )
    if instance is None:
        expense = Expense.objects.create(**values)
    else:
        for key, value in values.items():
            if key != "recorded_by":
                setattr(instance, key, value)
        instance.save()
        expense = instance

    _maybe_alert(project=project, category=category, over_budget=over_budget or total_over, user=user)
    return expense


def _maybe_alert(*, project, category, over_budget, user):
    """Emit an in-app notification when spend crosses the alert threshold."""
    from apps.notifications.services import notify

    plan = BudgetPlan.objects.filter(project=project).first()
    if plan is None:
        return

    if over_budget:
        notify(
            tenant_id=user.tenant_id,
            recipient=project.manager,
            title="Budget exceeded",
            message=(
                f"Project '{project.name}': category "
                f"'{category.name if category else 'general'}' is over budget."
            ),
            level="critical",
            link=f"/expenses?project={project.id}",
        )
        return

    # Threshold warning (e.g. 90% of a category's plan consumed).
    if category is not None and category.planned_amount > 0:
        consumed_pct = (category.actual_spent / category.planned_amount) * 100
        if consumed_pct >= plan.alert_threshold_percent:
            notify(
                tenant_id=user.tenant_id,
                recipient=project.manager,
                title="Budget threshold reached",
                message=(
                    f"Project '{project.name}': category '{category.name}' has "
                    f"used {consumed_pct:.0f}% of its planned budget."
                ),
                level="warning",
                link=f"/expenses?project={project.id}",
            )
    elif plan.total_amount > 0 and plan.total_spent / plan.total_amount * 100 >= plan.alert_threshold_percent:
        notify(tenant_id=user.tenant_id, title="Budget threshold reached", level="warning",
               message=f"Project '{project.name}' has reached its budget warning threshold.",
               link=f"/expenses?project={project.id}")


def budget_summary(plan: BudgetPlan):
    """Return a planned-vs-actual summary for a budget plan (FREQ-6/FREQ-9)."""
    categories = []
    for category in plan.categories.all():
        categories.append(
            {
                "id": category.id,
                "name": category.name,
                "planned": category.planned_amount,
                "actual": category.actual_spent,
                "remaining": category.remaining,
            }
        )
    return {
        "project_id": plan.project_id,
        "currency": plan.currency,
        "total_planned": plan.total_amount,
        "total_actual": plan.total_spent,
        "total_remaining": plan.total_remaining,
        "categories": categories,
    }
