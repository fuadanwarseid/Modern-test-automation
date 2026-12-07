from drf_spectacular.contrib.rest_framework_simplejwt import SimpleJWTScheme
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.common.tenant_context import apply_user_context


class TenantJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None
        user, token = result
        if not user.tenant_id or not user.tenant.is_active:
            raise PermissionDenied("An active fixture tenant is required.")
        apply_user_context(user)
        return user, token


class TenantJWTScheme(SimpleJWTScheme):
    target_class = TenantJWTAuthentication
