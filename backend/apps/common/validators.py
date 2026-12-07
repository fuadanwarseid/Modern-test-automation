from rest_framework import serializers


def validate_non_negative_amount(value):
    """Amounts must be >= 0 with at most two decimal places (SRS §4.13.1)."""
    if value is None:
        return value
    if value < 0:
        raise serializers.ValidationError("Amount must be zero or positive.")
    if value.as_tuple().exponent < -2:
        raise serializers.ValidationError("Amount may have at most two decimal places.")
    return value
