"""
Centralised exception handling — SRS §4.13.2.

A single DRF exception handler converts every error into a consistent JSON
envelope::

    {
        "error": {
            "error_code": "validation_error",
            "message": "Human readable summary.",
            "details": { ... optional field-level details ... }
        }
    }

Domain/business exceptions live here too so the service layer can raise
meaningful, HTTP-aware errors without importing view code.
"""
import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("wcpms")


# --- Domain / business exceptions -----------------------------------------
class BusinessRuleError(APIException):
    """A business rule was violated (e.g. expense exceeds remaining budget)."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The request violates a business rule."
    default_code = "business_rule_error"


class WorkflowError(APIException):
    """An illegal state transition was attempted (e.g. payment workflow)."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "This action is not allowed in the current state."
    default_code = "workflow_error"


class BudgetConfirmationRequired(BusinessRuleError):
    """An authorized user must explicitly confirm exceeding a budget."""
    default_code = "budget_confirmation_required"


class TenantIsolationError(APIException):
    """An attempt to access data across tenant boundaries was rejected."""

    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Cross-tenant access is not permitted."
    default_code = "tenant_isolation_error"


class QuotaExceededError(APIException):
    """A subscription quota (projects, users, storage) was exceeded."""

    status_code = status.HTTP_402_PAYMENT_REQUIRED
    default_detail = "Your subscription plan limit has been reached."
    default_code = "quota_exceeded"


class ConcurrencyError(APIException):
    """Optimistic-concurrency conflict (stale ``row_version``)."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "This record was modified by someone else. Please reload."
    default_code = "concurrency_conflict"


def _build_envelope(error_code, message, details=None):
    payload = {"error": {"error_code": error_code, "message": message}}
    if details:
        payload["error"]["details"] = details
    return payload


def api_exception_handler(exc, context):
    """Project-wide DRF exception handler.

    Normalises DRF, Django and unhandled exceptions into the WCPMS error
    envelope. Unhandled (500) errors are logged with a full traceback and
    return a generic message — stack traces are never sent to the client.
    """
    # Map a couple of native Django exceptions onto DRF equivalents first.
    if isinstance(exc, Http404):
        return Response(
            _build_envelope("not_found", "The requested resource was not found."),
            status=status.HTTP_404_NOT_FOUND,
        )
    if isinstance(exc, DjangoPermissionDenied):
        return Response(
            _build_envelope("permission_denied", "You do not have permission to do this."),
            status=status.HTTP_403_FORBIDDEN,
        )
    if isinstance(exc, DjangoValidationError):
        return Response(
            _build_envelope(
                "validation_error",
                "Validation failed.",
                {"non_field_errors": exc.messages},
            ),
            status=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, IntegrityError):
        # A DB constraint (e.g. a per-tenant unique name) was violated. Without
        # this, such collisions escape DRF's handler and surface as a 500.
        logger.warning("Database integrity error surfaced to API: %s", exc)
        return Response(
            _build_envelope(
                "integrity_error",
                "This conflicts with an existing record — it may be a duplicate "
                "or reference something that no longer exists.",
            ),
            status=status.HTTP_400_BAD_REQUEST,
        )

    response = drf_exception_handler(exc, context)

    if response is None:
        # Truly unexpected server error: log full trace, return safe message.
        view = context.get("view")
        logger.exception("Unhandled server error in %s: %s", view, exc)
        return Response(
            _build_envelope(
                "server_error",
                "An unexpected error occurred. Please try again later.",
            ),
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Normalise a DRF error response into our envelope.
    error_code = getattr(exc, "default_code", "error")
    detail = response.data
    message = "Request could not be processed."
    details = None

    if isinstance(detail, dict):
        if "detail" in detail and len(detail) == 1:
            message = str(detail["detail"])
        else:
            message = "Validation failed."
            details = detail
    elif isinstance(detail, list):
        message = "; ".join(str(item) for item in detail)
    else:
        message = str(detail)

    response.data = _build_envelope(error_code, message, details)["error"]
    response.data = {"error": response.data}
    return response
