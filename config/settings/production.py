"""Configurações para o Web Service de produção no Render."""

from .base import *  # noqa: F403,F401

from urllib.parse import urlparse

DEBUG = False

PASSWORD_HASHERS = [
    "accounts.hashers.TrilhaArgon2PasswordHasher",
    "accounts.hashers.TrilhaPBKDF2PasswordHasher",
]

# Produção nunca aceita fallback de chave, banco SQLite ou wildcard de host.
SECRET_KEY = required_env("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS")
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "ALLOWED_HOSTS deve conter somente os hosts reais da aplicação em produção."
    )

DATABASE_URL = required_env("DATABASE_URL")
DATABASES = {
    "default": dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=DATABASE_CONN_MAX_AGE,
        ssl_require=True,
    )
}
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
database_host = DATABASES["default"].get("HOST", "")
if database_host.startswith("db.") and database_host.endswith(".supabase.co"):
    project_ref = database_host[3:-len(".supabase.co")]
    DATABASES["default"].update(
        HOST="aws-1-sa-east-1.pooler.supabase.com",
        PORT=5432,
        USER=f"postgres.{project_ref}",
    )

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
if not CSRF_TRUSTED_ORIGINS:
    raise ImproperlyConfigured(
        "CSRF_TRUSTED_ORIGINS deve conter as origens HTTPS da aplicação."
    )

PUBLIC_BASE_URL = required_env("PUBLIC_BASE_URL").rstrip("/")
public_url = urlparse(PUBLIC_BASE_URL)
if public_url.scheme != "https" or not public_url.netloc:
    raise ImproperlyConfigured("PUBLIC_BASE_URL deve ser uma URL HTTPS pública.")

if EMAIL_BACKEND != "accounts.email_backend.BrevoEmailBackend":
    raise ImproperlyConfigured(
        "EMAIL_BACKEND na produção deve ser accounts.email_backend.BrevoEmailBackend."
    )
required_env("BREVO_API_KEY")
required_env("DEFAULT_FROM_EMAIL")

# A tela responde antes da chamada ao Brevo; a entrega fica registrada na tabela
# de entregas e o log continua informando sucesso ou falha de cada envio.
EMAIL_SEND_IN_BACKGROUND = True

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", True)
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", True)
SECURE_HSTS_SECONDS = int(env("SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", True)
SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", False)
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
