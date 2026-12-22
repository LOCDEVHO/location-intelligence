import os
import sys
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent
FRONTEND_DIST_DIR = REPO_ROOT / "frontend" / "dist"

SECRET_KEY = os.getenv("SECRET_KEY", "django-insecure-fallback-dev-key")
DEBUG = os.getenv("DEBUG", "True") == "True"

ALLOWED_HOSTS = [
    h.strip() for h in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost,.up.railway.app").split(",") if h.strip()
]

CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.getenv("CSRF_TRUSTED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,https://*.up.railway.app").split(",")
    if o.strip()
]

# Railway HTTPS Reverse Proxy Headers
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

INSTALLED_APPS = [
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
    "apps.reports",
    "apps.war_room",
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

TEMPLATE_DIRS = [FRONTEND_DIST_DIR] if FRONTEND_DIST_DIR.exists() else []

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": TEMPLATE_DIRS,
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

# Path SQLite mendukung Railway Persistent Volume via DB_PATH (mis. /app/backend/data/db.sqlite3)
DEFAULT_DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "db.sqlite3")))
DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Hybrid 3-Database Configuration
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": str(DEFAULT_DB_PATH),
    },
    "master_toko_db": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("MASTER_TOKO_DB_NAME", "postgres"),
        "USER": os.getenv("MASTER_TOKO_DB_USER"),
        "PASSWORD": os.getenv("MASTER_TOKO_DB_PASS"),
        "HOST": os.getenv("MASTER_TOKO_DB_HOST"),
        "PORT": os.getenv("MASTER_TOKO_DB_PORT", "5432"),
        "OPTIONS": {
            "sslmode": os.getenv("MASTER_TOKO_DB_SSLMODE", "require"),
            "connect_timeout": 10,
            "prepare_threshold": None,
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 3,
        },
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
        "OPTIONS": {
            "sslmode": os.getenv("BUKA_TOKO_DB_SSLMODE", "require"),
            "connect_timeout": 10,
            "prepare_threshold": None,
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 3,
        },
        "CONN_MAX_AGE": 0,
    }

TEST_RUNNER = "config.test_runner.HybridMultiDbTestRunner"

# Isolasi pengujian: CI memakai service PostgreSQL terisolasi, lokal memakai SQLite offline
if "test" in sys.argv:
    if os.getenv("CI") == "true":
        DATABASES["master_toko_db"]["TEST"] = {
            "NAME": "test_test_master_toko",
            "MIGRATE": False,
        }
    else:
        DATABASES["master_toko_db"] = {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(BASE_DIR / "test_master_toko.sqlite3"),
            "TEST": {
                "NAME": str(BASE_DIR / "test_master_toko.sqlite3"),
                "MIGRATE": False,
            },
        }
        DATABASES.pop("master_buka_toko_db", None)

DATABASE_ROUTERS = ["config.db_router.HybridDatabaseRouter"]

# Custom User Model (Wajib aktif sebelum migrate pertama)
AUTH_USER_MODEL = "accounts.User"

# Auth Redirects
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:resume"
LOGOUT_REDIRECT_URL = "accounts:login"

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
    o.strip()
    for o in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

LANGUAGE_CODE = "id"
TIME_ZONE = "Asia/Jakarta"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
if (FRONTEND_DIST_DIR / "assets").exists():
    STATICFILES_DIRS.append(FRONTEND_DIST_DIR / "assets")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_ROOT.mkdir(parents=True, exist_ok=True)

# Ekspose root file dari frontend/dist (seperti favicon/manifest) jika ada di produksi
WHITENOISE_ROOT = str(FRONTEND_DIST_DIR) if FRONTEND_DIST_DIR.is_dir() else None

STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
# Supabase Object Storage (NSA Report Artifacts)
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
SUPABASE_NSA_BUCKET = os.getenv("SUPABASE_NSA_BUCKET", "nsa-reports-artifacts")
SUPABASE_WAR_ROOM_PHOTOS_BUCKET = os.getenv("SUPABASE_WAR_ROOM_PHOTOS_BUCKET", "war-room-photos")
SUPABASE_WAR_ROOM_REPORTS_BUCKET = os.getenv("SUPABASE_WAR_ROOM_REPORTS_BUCKET", "war-room-reports")
