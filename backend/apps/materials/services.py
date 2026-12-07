"""Material stock-movement service with shortage alerting (UC-05)."""
from decimal import Decimal

from django.db import transaction

from apps.common.exceptions import BusinessRuleError

from .models import Material, MaterialMovement, MovementType


@transaction.atomic
def record_movement(*, material, movement_type, quantity, user, project=None, note="",
                    supplier="", unit_cost=None):
    """Apply a stock-in/out movement, updating the balance atomically.

    UC-05 A1: a stock-out exceeding the available balance is rejected.
    A shortage alert is raised when the resulting balance drops below the
    material's minimum threshold.

    ``supplier``/``unit_cost`` record purchase provenance on a stock-in and
    build the price history the recommendation engine reads (SRS §6.3); they
    are ignored on a stock-out.
    """
    quantity = Decimal(str(quantity))
    if quantity <= 0:
        raise BusinessRuleError(detail="Quantity must be greater than zero.")
    if movement_type not in MovementType.values:
        raise BusinessRuleError(detail="Choose stock-in or stock-out.")
    if movement_type == MovementType.STOCK_OUT and project is None:
        raise BusinessRuleError(detail="A destination project is required for stock-out.")
    if project is not None:
        from apps.projects.services import assert_project_visible
        assert_project_visible(user, project)

    # Lock the row to avoid race conditions on the running balance.
    material = Material.objects.select_for_update().get(pk=material.pk)

    if movement_type == MovementType.STOCK_OUT:
        if quantity > material.balance:
            raise BusinessRuleError(
                detail=(
                    f"Insufficient stock for '{material.name}'. "
                    f"Available: {material.balance} {material.unit}, requested: {quantity}."
                )
            )
        material.balance -= quantity
        supplier, unit_cost = "", None
    else:
        material.balance += quantity
    material.save()

    movement = MaterialMovement.objects.create(
        tenant_id=user.tenant_id,
        material=material,
        movement_type=movement_type,
        quantity=quantity,
        project=project,
        note=note,
        supplier=supplier,
        unit_cost=unit_cost,
        recorded_by=user,
    )

    if material.is_below_threshold:
        _shortage_alert(material, user)
    return movement


def _shortage_alert(material, user):
    from apps.notifications.services import notify

    notify(
        tenant_id=user.tenant_id,
        recipient=None,  # broadcast to tenant admins
        title="Low material stock",
        message=(
            f"'{material.name}' has dropped to {material.balance} {material.unit}, "
            f"below the reorder threshold of {material.min_threshold}."
        ),
        level="warning",
        link="/materials",
    )
