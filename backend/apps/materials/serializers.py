from rest_framework import serializers
from apps.common.serializers import TenantModelSerializer
from apps.common.validators import validate_non_negative_amount

from .models import Material, MaterialMovement, MovementType


class MaterialSerializer(TenantModelSerializer):
    def validate_min_threshold(self, value):
        return validate_non_negative_amount(value)

    def validate_unit_price(self, value):
        return validate_non_negative_amount(value)
    is_below_threshold = serializers.BooleanField(read_only=True)

    class Meta:
        model = Material
        fields = ["id", "name", "unit", "balance", "min_threshold", "unit_price",
                  "is_below_threshold", "created_at"]
        read_only_fields = ["id", "balance", "is_below_threshold", "created_at"]


class MaterialMovementSerializer(TenantModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)
    movement_type_display = serializers.CharField(
        source="get_movement_type_display", read_only=True
    )

    class Meta:
        model = MaterialMovement
        fields = ["id", "material", "material_name", "movement_type", "movement_type_display",
                  "quantity", "project", "note", "supplier", "unit_cost",
                  "recorded_by", "created_at"]
        read_only_fields = ["id", "recorded_by", "created_at"]

    def validate(self, attrs):
        """Purchase provenance belongs to a stock-in only (SRS §6.3).

        Accepting a supplier or unit cost on a stock-out would poison the price
        history the supplier recommendation is computed from, so reject it at
        the edge rather than silently dropping it.
        """
        attrs = super().validate(attrs)
        if attrs.get("quantity", 0) <= 0:
            raise serializers.ValidationError({"quantity": "Quantity must be greater than zero."})
        movement_type = attrs.get("movement_type", getattr(self.instance, "movement_type", None))
        if movement_type == MovementType.STOCK_OUT:
            if not attrs.get("project"):
                raise serializers.ValidationError({"project": "Choose the destination project for stock-out."})
            offending = [f for f in ("supplier", "unit_cost") if attrs.get(f)]
            if offending:
                raise serializers.ValidationError(
                    {f: "Only applicable to a stock-in movement." for f in offending}
                )
        if (attrs.get("unit_cost") is not None) and attrs["unit_cost"] <= 0:
            raise serializers.ValidationError(
                {"unit_cost": "Unit cost must be greater than zero."}
            )
        return attrs
