"""Request-scoped relationship validation (SRS FREQ-16).

Shared projects are selectable by their partners; their operational children
and staff remain private to the tenant that owns them.
"""
from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import TenantAwareModel


class TenantModelSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        user = getattr(self.context.get("request"), "user", None)
        if not user or not user.is_authenticated:
            return fields
        from apps.projects.models import Project
        from apps.projects.services import visible_projects_for

        for field in fields.values():
            related = getattr(field, "child_relation", field)
            queryset = getattr(related, "queryset", None)
            if queryset is None or field.read_only:
                continue
            model = queryset.model
            if model is Project:
                related.queryset = visible_projects_for(user)
            elif model is get_user_model():
                related.queryset = model.objects.filter(tenant_id=user.tenant_id, is_active=True)
            elif issubclass(model, TenantAwareModel):
                related.queryset = model.all_objects.filter(tenant_id=user.tenant_id)
        return fields

    def validate(self, attrs):
        attrs = super().validate(attrs)
        # Moving a record to another project/plan would detach its history.
        if self.instance:
            for field in ("project", "plan"):
                if field in attrs and getattr(attrs[field], "pk", None) != getattr(self.instance, f"{field}_id", None):
                    raise serializers.ValidationError({field: "This relationship cannot be changed."})
        return attrs
