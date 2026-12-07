import logging

from apps.common.tenant_context import bypass_tenant_scope

from .models import Notification

logger = logging.getLogger("wcpms")


def notify(*, tenant_id, title, message="", recipient=None, level="info", link="", event_key=None):
    """Create an in-app notification. Best-effort: never breaks the caller.

    ``recipient=None`` creates a tenant-wide broadcast. ``recipient`` may be a
    User instance or a user id.
    """
    try:
        recipient_id = getattr(recipient, "pk", recipient)
        with bypass_tenant_scope():
            if event_key:
                return Notification.objects.get_or_create(
                    tenant_id=tenant_id, event_key=event_key,
                    defaults=dict(recipient_id=recipient_id, title=title, message=message, level=level, link=link),
                )[0]
            return Notification.objects.create(
                tenant_id=tenant_id,
                recipient_id=recipient_id,
                title=title,
                message=message,
                level=level,
                link=link,
            )
    except Exception:  # noqa: BLE001 — notifications are non-critical
        logger.warning("Failed to create notification '%s'", title, exc_info=True)
        return None
