from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.common.exceptions import BusinessRuleError, TenantIsolationError
from apps.common.tenant_context import bypass_tenant_scope

from .models import Project


def visible_projects_for(user):
    """Return the queryset of projects the user's tenant may see."""
    if getattr(user, "is_super_admin", False):
        with bypass_tenant_scope():
            return Project.all_objects.all()

    tenant_id = user.tenant_id
    # ``all_objects`` is unscoped; we apply the explicit collaboration filter.
    return Project.all_objects.filter(
        Q(tenant_id=tenant_id)
        | Q(contractor_tenant_id=tenant_id)
        | Q(consultant_tenant_id=tenant_id)
    )


def assert_project_visible(user, project):
    """Raise if the project is not visible to the user (defence-in-depth)."""
    if getattr(user, "is_super_admin", False):
        return
    tenant_id = user.tenant_id
    if tenant_id not in {
        project.tenant_id,
        project.contractor_tenant_id,
        project.consultant_tenant_id,
    }:
        raise TenantIsolationError(detail="You do not have access to this project.")


def get_visible_project_or_raise(user, project_id):
    """Fetch a project by id, enforcing visibility."""
    project = visible_projects_for(user).filter(pk=project_id).first()
    if project is None:
        raise TenantIsolationError(detail="Project not found or not accessible.")
    return project


@transaction.atomic
def record_progress(*, project, percent_complete, narrative, user, report_date=None):
    """Create a ProgressUpdate and denormalise the latest % onto the project."""
    from .models import ProgressUpdate
    from decimal import Decimal

    assert_project_visible(user, project)
    percent_complete = Decimal(str(percent_complete))
    if not percent_complete.is_finite() or not 0 <= percent_complete <= 100:
        raise BusinessRuleError(detail="Progress must be between 0 and 100 percent.")
    project = Project.all_objects.select_for_update().get(pk=project.pk)

    update = ProgressUpdate.objects.create(
        tenant_id=user.tenant_id,
        project=project,
        report_date=report_date or timezone.localdate(),
        percent_complete=percent_complete,
        narrative=narrative,
        reported_by=user,
    )
    latest = ProgressUpdate.all_objects.filter(project=project).order_by("-report_date", "-id").first()
    project.progress_percent = latest.percent_complete
    project.save()
    return update
