"""Serializers for budget plans, categories and expenses."""
from rest_framework import serializers

from apps.common.validators import validate_non_negative_amount
from apps.common.serializers import TenantModelSerializer
from django.db.models import Sum

from .models import BudgetCategory, BudgetPlan, Expense


class BudgetCategorySerializer(TenantModelSerializer):
    actual_spent = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    remaining = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = BudgetCategory
        fields = ["id", "plan", "name", "planned_amount", "actual_spent", "remaining"]
        read_only_fields = ["id", "actual_spent", "remaining"]

    def validate_planned_amount(self, value):
        return validate_non_negative_amount(value)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        plan = attrs.get("plan", getattr(self.instance, "plan", None))
        amount = attrs.get("planned_amount", getattr(self.instance, "planned_amount", 0))
        allocated = BudgetCategory.objects.filter(plan=plan).exclude(pk=getattr(self.instance, "pk", None)).aggregate(total=Sum("planned_amount"))["total"] or 0
        if plan and allocated + amount > plan.total_amount:
            raise serializers.ValidationError({"planned_amount": "Category allocations cannot exceed the total budget."})
        return attrs


class BudgetPlanSerializer(TenantModelSerializer):
    alert_threshold_percent = serializers.IntegerField(min_value=0, max_value=100, required=False)
    categories = BudgetCategorySerializer(many=True, read_only=True)
    total_spent = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_remaining = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = BudgetPlan
        fields = [
            "id", "project", "total_amount", "currency", "alert_threshold_percent",
            "is_approved", "approved_by", "approved_at",
            "categories", "total_spent", "total_remaining", "row_version", "created_at",
        ]
        read_only_fields = ["id", "is_approved", "approved_by", "approved_at",
                            "total_spent", "total_remaining", "row_version", "created_at"]

    def validate_total_amount(self, value):
        validate_non_negative_amount(value)
        if self.instance and value < (self.instance.categories.aggregate(total=Sum("planned_amount"))["total"] or 0):
            raise serializers.ValidationError("Reduce the category allocations before lowering the total budget.")
        return value

    def validate_project(self, value):
        if value.tenant_id != self.context["request"].user.tenant_id:
            raise serializers.ValidationError("Only the owning organisation can manage this project's budget plan.")
        return value


class ExpenseSerializer(TenantModelSerializer):
    recorded_by_name = serializers.CharField(
        source="recorded_by.full_name", read_only=True, default=None
    )
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    # Optional explicit confirmation to record an over-budget expense (UC-03 A1).
    force = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Expense
        fields = [
            "id", "project", "category", "category_name", "amount", "expense_date",
            "description", "recorded_by", "recorded_by_name", "force", "created_at",
        ]
        read_only_fields = ["id", "recorded_by", "created_at"]

    def validate_amount(self, value):
        return validate_non_negative_amount(value)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        category = attrs.get("category", getattr(self.instance, "category", None))
        project = attrs.get("project", getattr(self.instance, "project", None))
        if category and category.plan.project_id != project.pk:
            raise serializers.ValidationError({"category": "Choose a category belonging to this project's budget."})
        return attrs
