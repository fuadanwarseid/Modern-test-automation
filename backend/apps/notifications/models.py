from django.conf import settings
from django.db import models

from apps.common.models import TenantAwareModel


class NotificationLevel(models.TextChoices):
    INFO = "info", "Info"
    WARNING = "warning", "Warning"
    CRITICAL = "critical", "Critical"


class Notification(TenantAwareModel):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
        related_name="notifications",
    )
    title = models.CharField(max_length=160)
    message = models.TextField(blank=True)
    level = models.CharField(
        max_length=10, choices=NotificationLevel.choices, default=NotificationLevel.INFO
    )
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    event_key = models.CharField(max_length=180, null=True, blank=True)

    class Meta(TenantAwareModel.Meta):
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "recipient", "is_read"])]
        constraints = [models.UniqueConstraint(fields=["tenant", "event_key"], name="unique_tenant_notification_event")]

    def __str__(self):
        return self.title
