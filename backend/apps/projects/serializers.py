from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from apps.common.serializers import TenantModelSerializer

from .models import Project, ProgressUpdate


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ('id', 'tenant', 'code', 'name', 'status', 'progress_percent')


class ProgressUpdateSerializer(TenantModelSerializer):
    percent_complete = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("100"))
    reported_by_name = serializers.CharField(
        source="reported_by.full_name", read_only=True, default=None
    )

    class Meta:
        model = ProgressUpdate
        fields = [
            "id", "project", "report_date", "percent_complete", "narrative",
            "reported_by", "reported_by_name", "created_at",
        ]
        read_only_fields = ["id", "reported_by", "created_at"]

    def validate_report_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Progress cannot be reported for a future date.")
        return value
