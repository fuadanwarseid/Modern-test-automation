from django.conf import settings
from django.db import models

from apps.common.models import TenantAwareModel

from .constants import ProjectStatus


class Project(TenantAwareModel):
    code = models.CharField(max_length=20, blank=True, db_index=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)

    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=20, choices=ProjectStatus.choices, default=ProjectStatus.CREATED
    )

    # People (must belong to the owning tenant — validated in the serializer).
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="managed_projects",
    )
    site_engineer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="engineered_projects",
    )

    # Collaborating tenants (set when a bid is awarded — see bidding app).
    contractor_tenant = models.ForeignKey(
        "tenants.Tenant", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="contracted_projects",
    )
    consultant_tenant = models.ForeignKey(
        "tenants.Tenant", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="supervised_projects",
    )

    budget_total = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    progress_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta(TenantAwareModel.Meta):
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uniq_project_name_per_tenant"),
        ]
        indexes = [models.Index(fields=["tenant", "status"])]

    def __str__(self):
        return f"{self.code or '—'} {self.name}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Assign a human-friendly code once the PK exists.
        if not self.code:
            self.code = f"PRJ-{self.pk:04d}"
            super().save(update_fields=["code"])


class ProgressUpdate(TenantAwareModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="progress_updates")
    report_date = models.DateField()
    percent_complete = models.DecimalField(max_digits=5, decimal_places=2)
    narrative = models.TextField(blank=True)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="progress_reports",
    )

    class Meta(TenantAwareModel.Meta):
        ordering = ["-report_date"]

    def __str__(self):
        return f"{self.project_id} @ {self.percent_complete}% ({self.report_date})"
