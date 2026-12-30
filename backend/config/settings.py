"""Django settings. Every deploy-specific value comes from the environment."""

import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env(name, default=""):
    return os.environ.get(name) or default


def env_bool(name, default=False):
    value = os.environ.get(name)
    return default if not value else value.lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in env(name, default).split(",") if item.strip()]


DEBUG = env_bool("DJANGO_DEBUG")
SECRET_KEY = env("DJANGO_SECRET_KEY")
if len(SECRET_KEY) < 32:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set to at least 32 characters.")

PUBLIC_URL = env("PUBLIC_URL", "http://localhost:8080").rstrip("/")
HTTPS = PUBLIC_URL.startswith("https://")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):  # set by Render on its own servers
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
# When set, X-Real-IP is only believed on requests that carry this secret (see throttling.py).
PROXY_SECRET = env("PROXY_SECRET")

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "apps.core",
    "apps.accounts",
    "apps.catalog",
    "apps.bookings",
    "apps.payments",
    "apps.waitlist",
    "apps.notifications",
    "apps.journey",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
APPEND_SLASH = False
# Only the API reference page is a template.
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "marketplace"),
        "USER": env("POSTGRES_USER", "marketplace"),
        "PASSWORD": env("POSTGRES_PASSWORD"),
        "HOST": env("POSTGRES_HOST", "db"),
        "PORT": env("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": 60,
    }
}
if env("DATABASE_URL"):  # hosted databases hand out one address with everything in it
    _url = urlsplit(env("DATABASE_URL").strip())
    DATABASES["default"].update(
        NAME=_url.path.lstrip("/"),
        USER=unquote(_url.username or ""),
        PASSWORD=unquote(_url.password or ""),
        HOST=_url.hostname,
        PORT=str(_url.port or 5432),
        OPTIONS={"sslmode": "require"},
    )
REDIS_URL = env("REDIS_URL", "redis://redis:6379/0")

CELERY_BROKER_URL = REDIS_URL
CELERY_BROKER_TRANSPORT_OPTIONS = {"socket_connect_timeout": 2}
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_TASK_ACKS_LATE = True  # a job survives a worker restart; every job is safe to repeat
CELERY_BEAT_SCHEDULE = {
    "sweep-waitlists": {
        "task": "apps.waitlist.tasks.sweep_waitlists",
        "schedule": 10,
        "options": {"expires": 10},
    },
    "send-follow-ups": {
        "task": "apps.journey.tasks.send_follow_ups",
        "schedule": 60,
        "options": {"expires": 60},
    },
    "retry-refunds": {
        "task": "apps.payments.tasks.retry_refunds",
        "schedule": 300,
        "options": {"expires": 300},
    },
}

AUTH_USER_MODEL = "accounts.User"
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_TZ = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    # Deny by default: public endpoints have to opt out explicitly.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_THROTTLE_CLASSES": ["apps.core.throttling.TokenBucketThrottle"],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.PagePagination",
    "EXCEPTION_HANDLER": "apps.core.exceptions.api_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "apps.core.api_docs.DocumentedSchema",
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Prahar API",
    "VERSION": "1.0.0",
    "DESCRIPTION": (
        "Every failed request answers with `{\"error\": {\"code\", \"message\", \"fields\"?}}`. "
        "Prices are in paise and times in UTC.\n\n"
        "**To try it:** run *Sign in to a demo account*, copy `access`, and paste it into Authorize."
    ),
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "BookingStatus": "apps.bookings.models.Booking.Status",
        "SessionStatus": "apps.catalog.models.Session.Status",
        "WaitlistStatus": "apps.waitlist.models.WaitlistEntry.Status",
        "WritableSessionStatus": [("draft", "Draft"), ("published", "Published")],
    },
    "SWAGGER_UI_DIST": "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.29.0",
    "SWAGGER_UI_FAVICON_HREF": "/favicon.svg",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(env("JWT_ACCESS_MINUTES", "15"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(env("JWT_REFRESH_DAYS", "7"))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}
REFRESH_COOKIE = "refresh_token"
OAUTH_STATE_COOKIE = "oauth_state"
AUTH_COOKIE_PATH = "/api/auth"

# Token buckets: scope -> (capacity = biggest burst, tokens refilled per minute).
RATE_LIMITS = {
    "default": (120, 240),
    "auth": (10, 10),
    "booking": (10, 20),
    "payment": (15, 30),
    "upload": (5, 10),
}

OAUTH = {
    "google": {
        "client_id": env("GOOGLE_CLIENT_ID"),
        "client_secret": env("GOOGLE_CLIENT_SECRET"),
    },
    "github": {
        "client_id": env("GITHUB_CLIENT_ID"),
        "client_secret": env("GITHUB_CLIENT_SECRET"),
    },
}
ENABLE_DEMO_LOGIN = env_bool("ENABLE_DEMO_LOGIN")

RAZORPAY = {
    "key_id": env("RAZORPAY_KEY_ID"),
    "key_secret": env("RAZORPAY_KEY_SECRET"),
    "webhook_secret": env("RAZORPAY_WEBHOOK_SECRET"),
    "api_url": "https://api.razorpay.com/v1",
}
BOOKING_HOLD_MINUTES = int(env("BOOKING_HOLD_MINUTES", "10"))
WAITLIST_OFFER_MINUTES = int(env("WAITLIST_OFFER_MINUTES", "15"))

# Without an SMTP server, emails are printed in the worker's log.
EMAIL_HOST = env("EMAIL_HOST")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env("EMAIL_FROM", "Prahar <no-reply@localhost>")
EMAIL_BACKEND = f"django.core.mail.backends.{'smtp' if EMAIL_HOST else 'console'}.EmailBackend"

STORAGE = {
    "endpoint": env("S3_ENDPOINT", "http://minio:9000"),
    "access_key": env("S3_ACCESS_KEY"),
    "secret_key": env("S3_SECRET_KEY"),
    "bucket": env("S3_BUCKET", "media"),
    "region": env("S3_REGION", "us-east-1"),
    # Where browsers load images from. Blank: Nginx serves them at /media/ from MinIO.
    "public_url": env("S3_PUBLIC_URL").rstrip("/"),
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
