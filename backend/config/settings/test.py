"""Test-only configuration for the standalone three-workflow artifact."""
from os import environ
from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured


address = urlsplit(environ.get("TEST_DATABASE_URL", ""))
if (
    address.scheme not in {"postgresql", "postgres"}
    or address.hostname not in {"localhost", "127.0.0.1", "::1"}
    or address.path not in {"/wcpms_test_runner", "/wcpms_e2e"}
    or address.query
    or address.fragment
    or not address.username
):
    raise ImproperlyConfigured("Set TEST_DATABASE_URL to the local wcpms_test_runner or wcpms_e2e PostgreSQL database.")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": address.path[1:],
        "USER": unquote(address.username),
        "PASSWORD": unquote(address.password or ""),
        "HOST": address.hostname,
        "PORT": address.port or 5432,
    },
}
SECRET_KEY = "wcpms-assignment-synthetic-test-only-do-not-deploy"
DEBUG = False
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
ROOT_URLCONF = "config.urls"
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "rest_framework",
    "corsheaders",
    "django_filters",
    "drf_spectacular",
    "apps.common",
    "apps.tenants",
    "apps.accounts",
    "apps.projects",
    "apps.materials",
    "apps.budget",
    "apps.notifications",
]
MIDDLEWARE = ["corsheaders.middleware.CorsMiddleware", "apps.common.middleware.TenantContextMiddleware"]
CORS_ALLOWED_ORIGINS = ["http://127.0.0.1:55173"]
AUTH_USER_MODEL = "accounts.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DEFAULT_CURRENCY = "ETB"
USE_TZ = True
TIME_ZONE = "UTC"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.accounts.authentication.TenantJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.common.exceptions.api_exception_handler",
    "PAGE_SIZE": 50,
}
SPECTACULAR_SETTINGS = {"TITLE": "WCPMS Assessment API", "VERSION": "1.0.0"}
