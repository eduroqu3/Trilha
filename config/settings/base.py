"""Configurações compartilhadas entre os ambientes do TRILHA."""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(name, default=None):
    return os.getenv(name, default)


def env_bool(name, default=False):
    return env(name, str(default)).lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in env(name, default).split(",") if item.strip()]


def required_env(name):
    value = env(name)
    if not value:
        raise ImproperlyConfigured(f"A variável de ambiente {name} é obrigatória.")
    return value


SECRET_KEY = required_env("DJANGO_SECRET_KEY")
DEBUG = env_bool("DEBUG", False)
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "accounts.middleware.SessionGuardMiddleware",
    "accounts.middleware.RequirePasswordChangeMiddleware",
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
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "accounts": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "accounts.email": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "accounts.auth_timing": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
WSGI_APPLICATION = "config.wsgi.application"

DATABASE_URL = env("DATABASE_URL")
DATABASE_CONN_MAX_AGE = int(env("DATABASE_CONN_MAX_AGE", "60"))
if not DATABASE_URL:
    raise ImproperlyConfigured("DATABASE_URL do PostgreSQL é obrigatória.")
DATABASES = {
    "default": dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=DATABASE_CONN_MAX_AGE,
        ssl_require=not DEBUG,
    )
}
# O pooler do Supabase encerra conexões ociosas; a checagem evita erros de
# conexão reaproveitada e a necessidade de reiniciar o serviço.
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:dashboard"
LOGOUT_REDIRECT_URL = "home"
AUTHENTICATION_BACKENDS = ["accounts.backends.TrilhaModelBackend"]
# O mesmo hasher em todos os ambientes: o cenário criado localmente usa as
# mesmas senhas que a produção confere, sem cair no PBKDF2 de conferência.
PASSWORD_HASHERS = [
    "accounts.hashers.TrilhaArgon2PasswordHasher",
    "accounts.hashers.TrilhaPBKDF2PasswordHasher",
]
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "TRILHA <no-reply@localhost>")
EMAIL_BACKEND = env("EMAIL_BACKEND", "accounts.email_backend.BrevoEmailBackend")
BREVO_API_KEY = env("BREVO_API_KEY", "")
BREVO_API_URL = env("BREVO_API_URL", "https://api.brevo.com/v3/smtp/email")
EMAIL_TIMEOUT = int(env("EMAIL_TIMEOUT", "10"))
PUBLIC_BASE_URL = env("PUBLIC_BASE_URL", "")
PASSWORD_RESET_TIMEOUT = 3600
# Em produção o envio roda depois da resposta; nos testes e no ambiente local
# ele permanece síncrono para manter o resultado previsível.
EMAIL_SEND_IN_BACKGROUND = False

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "config.views.csrf_failure"

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [
    ("css", BASE_DIR / "static/css"),
    ("img", BASE_DIR / "static/img"),
    ("js", BASE_DIR / "static/js"),
]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
