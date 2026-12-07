from django.db import models

from apps.common.enums import TenantType


class Tenant(models.Model):
    name = models.CharField(max_length=150)
    tenant_type = models.CharField(max_length=20, choices=TenantType.choices)
    is_active = models.BooleanField(default=True)
