"""
Tenant-context middleware.

Responsibilities:
* For session-authenticated requests (e.g. the Django admin) the user is
  already resolved by ``AuthenticationMiddleware`` (which runs earlier), so
  we can bind the tenant context here.
* For JWT/cookie API requests the user is resolved later by DRF's
  authentication class, which binds the context itself.
* In all cases we clear the context after the response so that thread reuse
  under WSGI never leaks one request's tenant into the next.
"""
from .tenant_context import apply_user_context, clear_context


class TenantContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Session-authenticated requests (admin) already have request.user.
        user = getattr(request, "user", None)
        apply_user_context(user)
        try:
            response = self.get_response(request)
        finally:
            clear_context()
        return response
