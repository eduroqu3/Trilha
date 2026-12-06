# Inicia o servidor local para capturas e vídeos usando SOMENTE o banco de
# demonstração. Aborta se o banco não for o PostgreSQL local de demonstração.
param(
    [string]$DatabaseUrl = "postgresql://postgres@127.0.0.1:55432/trilha_demo",
    [string]$Bind = "127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$env:DATABASE_URL = $DatabaseUrl
$env:DJANGO_SETTINGS_MODULE = "config.settings.demo"
$env:EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
$env:DATABASE_CONN_MAX_AGE = "0"
$env:PUBLIC_BASE_URL = "http://$Bind"
$env:PYTHONIOENCODING = "utf-8"

$check = & ".\.venv\Scripts\python.exe" -c @"
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.demo')
django.setup()
from django.db import connection
settings = connection.settings_dict
print(f'{settings.get(\"NAME\")}@{settings.get(\"HOST\")}:{settings.get(\"PORT\")}')
"@
if ($LASTEXITCODE -ne 0) { throw "Configuração recusada." }
Write-Host "Banco de demonstração confirmado: $check"

& ".\.venv\Scripts\python.exe" manage.py runserver $Bind --noreload
