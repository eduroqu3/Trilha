"""Configuração exclusiva para demonstrações locais (capturas e vídeos).

Ela herda o ambiente local, mas:
- força o envio de email para o console (nenhum email sai da máquina);
- recusa iniciar se o banco não for o PostgreSQL local de demonstração.

O banco de demonstração é identificado por host local e nome iniciado por
"trilha_demo". O Supabase Trilha (ambiente ativo) é recusado por construção,
mesmo que o .env aponte para ele por engano.
"""

import os

os.environ["EMAIL_BACKEND"] = "django.core.mail.backends.console.EmailBackend"

from django.core.exceptions import ImproperlyConfigured  # noqa: E402

from .local import *  # noqa: F403,E402

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
BREVO_API_KEY = ""
PUBLIC_BASE_URL = "http://127.0.0.1:8000"
DATABASES["default"]["CONN_MAX_AGE"] = 0  # noqa: F405

_database = DATABASES["default"]  # noqa: F405
_host = str(_database.get("HOST") or "").lower()
_name = str(_database.get("NAME") or "")
if _host not in {"127.0.0.1", "localhost", "::1"} or not _name.startswith("trilha_demo"):
    raise ImproperlyConfigured(
        "config.settings.demo só pode ser usado com o banco local de demonstração "
        f"(recebido: {_name or 'sem nome'}@{_host or 'sem host'})."
    )
