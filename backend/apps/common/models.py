"""
Abstract base models shared across all WCPMS apps.

* ``TimeStampedModel`` adds ``created_at`` / ``updated_at`` audit timestamps
  (SRS §4.9.2 — every table carries these).
* ``TenantAwareModel`` adds the mandatory ``tenant`` foreign key that is the
  primary mechanism enforcing multi-tenant data isolation (SRS FREQ-16),
  plus an optimistic-concurrency ``row_version`` (SRS §4.13.1).
"""
from django.db import models

from .managers import AllObjectsManager, TenantManager
from .tenant_context import get_current_tenant_id


class TimeStampedModel(models.Model):
    """Adds self-managed created/updated timestamps."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class TenantAwareModel(TimeStampedModel):
    """Base class for every tenant-owned entity.

    The ``tenant`` FK is non-nullable. On ``save`` the tenant is auto-filled
    from the active context when not explicitly set, so application code
    rarely needs to assign it by hand. ``objects`` is tenant-scoped;
    ``all_objects`` is the unscoped manager for privileged use.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="%(class)ss",
        db_index=True,
    )
    # Optimistic concurrency control (SRS §4.13.1): incremented on each save.
    row_version = models.PositiveIntegerField(default=0)

    objects = TenantManager()
    all_objects = AllObjectsManager()

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        # Auto-bind the active tenant when the caller did not set one.
        if self.tenant_id is None:
            current = get_current_tenant_id()
            if current is not None:
                self.tenant_id = current
        # Bump the optimistic-concurrency version on every persisted change.
        self.row_version = (self.row_version or 0) + 1
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"row_version"}
        super().save(*args, **kwargs)
