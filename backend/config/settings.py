import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


DEBUG = os.getenv("DJANGO_DEBUG", "0") == "1"
SECRET_KEY = os.getenv("SECRET_KEY") or (get_random_secret_key() if DEBUG else "")
if not DEBUG and (
    len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith("django-insecure-")
):
    raise ImproperlyConfigured("Set a strong production SECRET_KEY (50+ characters).")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "Configure SECRET_KEY or explicitly enable DJANGO_DEBUG for local development."
    )

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]" if DEBUG else "")
if not DEBUG and (
    not ALLOWED_HOSTS or any("*" in host or host.startswith(".") for host in ALLOWED_HOSTS)
):
    raise ImproperlyConfigured("Configure explicit DJANGO_ALLOWED_HOSTS.")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")
if not DEBUG and any(
    not origin.startswith("https://") or "*" in origin or "/" in origin[8:]
    for origin in CSRF_TRUSTED_ORIGINS
):
    raise ImproperlyConfigured("Use exact HTTPS origins without a trailing slash.")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG and os.getenv("DJANGO_HSTS_INCLUDE_SUBDOMAINS") == "1"
SECURE_HSTS_PRELOAD = SECURE_HSTS_INCLUDE_SUBDOMAINS and os.getenv("DJANGO_HSTS_PRELOAD") == "1"
if os.getenv("DJANGO_BEHIND_HTTPS_PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "clients",
    "plans",
    "subscriptions",
    "payments",
    "whatsapp",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "clients.demo.context",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
WSGI_APPLICATION = "config.wsgi.application"

if os.getenv("DEMO_MODE", "0") not in ("0", "1"):
    raise ImproperlyConfigured("DEMO_MODE must be 0 or 1.")
DEMO_MODE = os.getenv("DEMO_MODE", "0") == "1"
PYTHONANYWHERE = os.getenv("NEXT_PAY_PYTHONANYWHERE") == "1"
if DEMO_MODE:
    SESSION_COOKIE_NAME = "nextpay_demo"
    CSRF_COOKIE_NAME = "nextpay_demo_csrf"
    SESSION_COOKIE_AGE = 3600
    DATA_UPLOAD_MAX_MEMORY_SIZE = 65536
    DATA_UPLOAD_MAX_NUMBER_FIELDS = 32
    DATA_UPLOAD_MAX_NUMBER_FILES = 0

db_engine = (
    "sqlite" if DEMO_MODE else os.getenv("DB_ENGINE", "mssql" if os.getenv("DB_NAME") else "sqlite")
)
if db_engine == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / ("demo.sqlite3" if DEMO_MODE else "db.sqlite3"),
            **({"OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 10}} if DEMO_MODE else {}),
        }
    }
elif db_engine == "mssql":
    database_env = {key: os.getenv(f"DB_{key}") for key in ("NAME", "USER", "PASSWORD", "HOST")}
    if not all(database_env.values()):
        raise ImproperlyConfigured("Configure DB_NAME, DB_USER, DB_PASSWORD and DB_HOST.")
    DATABASES = {
        "default": {
            "ENGINE": "mssql",
            **database_env,
            "PORT": os.getenv("DB_PORT", "1433"),
            "OPTIONS": {
                "driver": "ODBC Driver 18 for SQL Server",
                "extra_params": "Encrypt=yes;TrustServerCertificate=no",
                "connection_timeout": 30,
            },
        }
    }
else:
    raise ImproperlyConfigured("DB_ENGINE must be sqlite or mssql.")

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{validator}"}
    for validator in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR.parent / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

LOGIN_URL = "login_client"
LOGIN_REDIRECT_URL = "home_client"
LOGOUT_REDIRECT_URL = "login_client"

STRIPE_SECRET_KEY = None if DEMO_MODE else os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = None if DEMO_MODE else os.getenv("STRIPE_WEBHOOK_SECRET")
