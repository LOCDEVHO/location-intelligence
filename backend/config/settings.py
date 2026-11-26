import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("SECRET_KEY", "django-insecure-fallback-dev-key")
DEBUG = os.getenv("DEBUG", "True") == "True"
ALLOWED_HOSTS = [
    h.strip() for h in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "corsheaders",
    # Local apps
    "apps.accounts",
    "apps.dashboard",
    "apps.master_toko",
    "apps.master_buka_toko",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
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
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Hybrid 3-Database Configuration
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    },
    "master_toko_db": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("MASTER_TOKO_DB_NAME", "postgres"),
        "USER": os.getenv("MASTER_TOKO_DB_USER"),
        "PASSWORD": os.getenv("MASTER_TOKO_DB_PASS"),
        "HOST": os.getenv("MASTER_TOKO_DB_HOST"),
        "PORT": os.getenv("MASTER_TOKO_DB_PORT", "5432"),
        "OPTIONS": {"sslmode": "require", "connect_timeout": 10, "prepare_threshold": None},
        "CONN_MAX_AGE": 0,
    },
}

# Daftarkan master_buka_toko_db hanya jika kredensialnya sudah diisi di .env
if os.getenv("BUKA_TOKO_DB_PASS") and not os.getenv("BUKA_TOKO_DB_PASS").startswith("ISI_"):
    DATABASES["master_buka_toko_db"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("BUKA_TOKO_DB_NAME", "postgres"),
        "USER": os.getenv("BUKA_TOKO_DB_USER"),
        "PASSWORD": os.getenv("BUKA_TOKO_DB_PASS"),
        "HOST": os.getenv("BUKA_TOKO_DB_HOST"),
        "PORT": os.getenv("BUKA_TOKO_DB_PORT", "5432"),
        "OPTIONS": {"sslmode": "require", "connect_timeout": 10, "prepare_threshold": None},
        "CONN_MAX_AGE": 60,
    }

DATABASE_ROUTERS = ["config.db_router.HybridDatabaseRouter"]

# Custom User Model (Wajib aktif sebelum migrate pertama)
AUTH_USER_MODEL = "accounts.User"

# Auth Redirects
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:resume"
LOGOUT_REDIRECT_URL = "accounts:login"

# Django REST Framework
from datetime import timedelta

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=8),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": False,
    "USER_ID_FIELD": "nik",
    "USER_ID_CLAIM": "user_nik",
    "AUTH_HEADER_TYPES": ("Bearer",),
}

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

LANGUAGE_CODE = "id"
TIME_ZONE = "Asia/Jakarta"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}