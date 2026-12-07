"""
Request-scoped tenant context.

This module is the cornerstone of the multi-tenant data isolation required
by SRS FREQ-16 / §4.2. The currently active tenant is stored in a
``contextvars.ContextVar`` (safe under both WSGI threads and ASGI tasks).

* ``TenantContextMiddleware`` sets the tenant for the duration of a request
  based on the authenticated user.
* ``TenantManager`` reads the context to inject a mandatory ``tenant_id``
  filter on every query.
* ``bypass_tenant_scope()`` is the *single, explicit* escape hatch used by
  the platform Super Admin and by trusted system code (migrations, seed
  commands, Celery maintenance tasks).
"""
import contextlib
import contextvars
from typing import Iterator, Optional

# None means "no tenant bound" (e.g. anonymous requests, login, system code).
_current_tenant_id: contextvars.ContextVar[Optional[int]] = contextvars.ContextVar(
    "wcpms_current_tenant_id", default=None
)
# When True, the tenant filter is intentionally skipped (Super Admin / system).
_tenant_scope_bypassed: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "wcpms_tenant_scope_bypassed", default=False
)


def set_current_tenant_id(tenant_id: Optional[int]) -> contextvars.Token:
    """Bind ``tenant_id`` as the active tenant; returns a reset token."""
    return _current_tenant_id.set(tenant_id)


def get_current_tenant_id() -> Optional[int]:
    """Return the active tenant id, or ``None`` if none is bound."""
    return _current_tenant_id.get()


def reset_current_tenant(token: contextvars.Token) -> None:
    """Restore the previous tenant context using a token from ``set``."""
    _current_tenant_id.reset(token)


def is_tenant_scope_bypassed() -> bool:
    """Return True when tenant filtering is explicitly disabled."""
    return _tenant_scope_bypassed.get()


@contextlib.contextmanager
def tenant_context(tenant_id: Optional[int]) -> Iterator[None]:
    """Temporarily bind a tenant for the enclosed block.

    Example::

        with tenant_context(tenant.id):
            Project.objects.create(name="...")
    """
    token = _current_tenant_id.set(tenant_id)
    try:
        yield
    finally:
        _current_tenant_id.reset(token)


@contextlib.contextmanager
def bypass_tenant_scope() -> Iterator[None]:
    """Temporarily disable tenant filtering (privileged / system use only)."""
    token = _tenant_scope_bypassed.set(True)
    try:
        yield
    finally:
        _tenant_scope_bypassed.reset(token)


def apply_user_context(user) -> None:
    """Bind tenant context from an authenticated user.

    Called by both the JWT authentication class and the tenant middleware.
    A platform Super Admin (or a Django superuser) gets full cross-tenant
    visibility via scope bypass; every other user is pinned to their tenant.
    """
    if not user or not getattr(user, "is_authenticated", False):
        return
    if getattr(user, "is_super_admin", False) or getattr(user, "is_superuser", False):
        _tenant_scope_bypassed.set(True)
        _current_tenant_id.set(None)
    else:
        _tenant_scope_bypassed.set(False)
        _current_tenant_id.set(getattr(user, "tenant_id", None))


def clear_context() -> None:
    """Reset both context variables to their defaults.

    Invoked at the end of every request so that thread reuse under WSGI does
    not leak one request's tenant into the next.
    """
    _current_tenant_id.set(None)
    _tenant_scope_bypassed.set(False)
