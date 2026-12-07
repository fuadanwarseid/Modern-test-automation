"""
Tenant-aware model manager and queryset.

``TenantManager`` transparently injects a ``tenant_id`` filter derived from
the request-scoped tenant context (SRS FREQ-16). This is defence-in-depth:
even if a view forgets to scope a query, the manager still prevents data
from leaking across tenant boundaries — unless scope is *explicitly*
bypassed via ``bypass_tenant_scope()`` (Super Admin / system code).
"""
from django.db import models

from .tenant_context import get_current_tenant_id, is_tenant_scope_bypassed


class TenantQuerySet(models.QuerySet):
    """QuerySet that exposes an explicit, context-independent tenant filter."""

    def for_tenant(self, tenant_id):
        """Return only rows belonging to ``tenant_id``."""
        return self.filter(tenant_id=tenant_id)


class TenantManager(models.Manager.from_queryset(TenantQuerySet)):
    """Default manager that auto-scopes queries to the active tenant.

    Behaviour:
    * scope bypassed  -> return everything (privileged/system),
    * tenant bound     -> filter by that tenant,
    * nothing bound    -> return an *empty* queryset.

    The "nothing bound -> empty" rule is a safety default: tenant-owned data
    must never be returned without an explicit tenant context. System code
    that legitimately needs cross-tenant access must opt in with
    ``bypass_tenant_scope()``.
    """

    def get_queryset(self):
        qs = super().get_queryset()
        if is_tenant_scope_bypassed():
            return qs
        tenant_id = get_current_tenant_id()
        if tenant_id is None:
            return qs.none()
        return qs.filter(tenant_id=tenant_id)


class AllObjectsManager(models.Manager.from_queryset(TenantQuerySet)):
    """Unscoped manager (``all_objects``) for admin and reporting joins."""

    pass
