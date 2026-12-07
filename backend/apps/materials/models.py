"""Material catalog and stock-movement models (FREQ-8, UC-05)."""
from django.conf import settings
from django.db import models

from apps.common.models import TenantAwareModel


class MovementType(models.TextChoices):
    STOCK_IN = "in", "Stock In"
    STOCK_OUT = "out", "Stock Out"


class Material(TenantAwareModel):
    name = models.CharField(max_length=120)
    unit = models.CharField(max_length=20, help_text="Unit of measure, e.g. bag, m³, kg.")
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    min_threshold = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    class Meta(TenantAwareModel.Meta):
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uniq_material_per_tenant"),
        ]

    def __str__(self):
        return f"{self.name} ({self.balance} {self.unit})"

    @property
    def is_below_threshold(self):
        return self.balance < self.min_threshold


class MaterialMovement(TenantAwareModel):
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name="movements")
    movement_type = models.CharField(max_length=3, choices=MovementType.choices)
    quantity = models.DecimalField(max_digits=14, decimal_places=2)
    # For stock-out: the project the material was issued to.
    project = models.ForeignKey(
        "projects.Project", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="material_movements",
    )
    note = models.CharField(max_length=255, blank=True)
    # Purchase provenance — only meaningful on a stock-in, which is what makes
    # this table the price history the recommendation engine reads for its
    # "preferred supplier by historical price" rule (SRS §6.3).
    supplier = models.CharField(
        max_length=120, blank=True,
        help_text="Supplier this stock-in was purchased from (stock-in only).",
    )
    unit_cost = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        help_text="Price paid per unit on this stock-in (stock-in only).",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="material_movements",
    )

    class Meta(TenantAwareModel.Meta):
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "material", "movement_type"]),
            # Supports the per-(material, supplier) price aggregation in
            # apps.recommendations.services.supplier_preference.
            models.Index(fields=["tenant", "material", "supplier"]),
        ]

    def __str__(self):
        return f"{self.get_movement_type_display()} {self.quantity} of {self.material_id}"
