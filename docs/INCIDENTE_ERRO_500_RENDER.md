# Incidente — erro 500 no Render

## Sintoma

Após o deploy do commit `4d07def`, o serviço `TrilhaAtual` aparecia como `live`, mas a página inicial retornava `Server Error (500)`. Os logs do Render mostravam várias respostas `GET /` com status 500, enquanto o Gunicorn iniciava normalmente.

## Causa encontrada

A configuração de `STATICFILES_DIRS` havia sido dividida em três caminhos absolutos:

```python
STATICFILES_DIRS = [
    BASE_DIR / "static/css",
    BASE_DIR / "static/img",
    BASE_DIR / "static/js",
]
```

O Django coletava os arquivos sem os prefixos originais. Por exemplo, `static/img/favicon.svg` virava `staticfiles/favicon.svg`, mas os templates solicitavam `img/favicon.svg`.

Com o WhiteNoise usando `CompressedManifestStaticFilesStorage`, a renderização do template falhava com:

```text
ValueError: Missing staticfiles manifest entry for 'img/favicon.svg'
```

Como `DEBUG=False`, o navegador recebia apenas `Server Error (500)`.

## Correção aplicada

Os diretórios foram mantidos separados, mas com seus prefixos explícitos:

```python
STATICFILES_DIRS = [
    ("css", BASE_DIR / "static/css"),
    ("img", BASE_DIR / "static/img"),
    ("js", BASE_DIR / "static/js"),
]
```

Assim, a coleta preserva os caminhos esperados:

```text
staticfiles/css/app.css
staticfiles/img/favicon.svg
staticfiles/img/hero.svg
staticfiles/js/password-toggle.js
```

O fonte Tailwind em `static/src` continua fora da coleta de produção, porque não é incluído nesses diretórios distribuíveis.

## Validações locais

Todas foram executadas sem SQLite:

```powershell
python manage.py check --settings=config.settings.local
python manage.py shell --settings=config.settings.local -c "from django.db import connection; connection.ensure_connection(); print('POSTGRES_CONNECTION_OK')"
python manage.py test accounts --noinput --settings=config.settings.local
```

Resultado:

- Conexão PostgreSQL Supabase confirmada.
- 7 testes passaram usando o banco de testes PostgreSQL.
- `collectstatic` de produção gerou o manifesto corretamente.
- `staticfiles/img/favicon.svg` foi encontrado.
- GET `/` com `config.settings.production` retornou HTTP 200.

## Deploy Render

O serviço usa:

```text
Build: bash build.sh
Start: gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
```

O auto-deploy ocorre a cada push na branch `master`. Depois do deploy, testar:

```text
https://trilhaatual.onrender.com/
```

Também conferir no log do Render:

```text
Your service is live
GET / ... 200
```

Migrations continuam fora do `build.sh` e não foram executadas no banco de produção. Elas exigem autorização separada.

## Execução local

Com Python 3.12.11 e a `DATABASE_URL` do PostgreSQL Supabase Trilha no `.env`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check --settings=config.settings.local
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/`. O ambiente local exige `DATABASE_URL`; não usar SQLite para os testes deste projeto.


## Incidente adicional — erro 500 após autenticação

### Reprodução e diagnóstico

Em 02/12/2026, o login manual com a conta sintética de coordenação reproduziu `POST /conta/entrar/` com HTTP 500 no Render. O deploy ativo era o commit `c15cc33`. Após habilitar o encaminhamento de exceções Django para os logs, o traceback mostrou `psycopg.OperationalError`: o host do PostgreSQL resolvia para IPv6, mas a rede do serviço Render retornava `Network is unreachable`.

O fluxo local, usando o PostgreSQL do projeto Supabase Trilha, autenticou a mesma conta e redirecionou corretamente para `/conta/painel/`. O banco autorizado também foi conferido somente por leitura: as tabelas de usuários, escolas, auditoria e sessões existiam, e as migrações `accounts.0001` e `accounts.0002` estavam aplicadas.

### Correção aplicada

A configuração de produção passou a usar automaticamente o **Session Pooler IPv4 oficial** do projeto Trilha quando a `DATABASE_URL` aponta para o host direto `db.<ref>.supabase.co`. O endpoint confirmado no dashboard do projeto é `aws-1-sa-east-1.pooler.supabase.com:5432`, com usuário `postgres.<ref>`, banco `postgres`, SSL obrigatório e a senha já existente na variável `DATABASE_URL`. Isso evita a tentativa de rota IPv6 indisponível na rede do Render. A configuração de logging também foi adicionada para encaminhar exceções Django ao log do serviço.

Não foi feita nenhuma migração nem alteração de dados no banco de produção.

Validações locais após a alteração:

- conexão direta com o Session Pooler oficial confirmada;
- Django com `config.settings.production` conectou ao pooler, sem SQLite;
- 7 testes de `accounts` passaram usando o PostgreSQL Supabase Trilha;
- `check` passou; `check --deploy` mantém somente os avisos esperados do ambiente local;
- a autenticação local anterior com POST de login seguido de `/conta/painel/` retornou HTTP 200.

### Resultado no Render

O commit `ed23e2c` foi publicado em `origin/master` e o auto-deploy do serviço `TrilhaAtual` terminou com status `live`. O login manual com `coordenacao1@teste.trilha.local` e a senha sintética padrão redirecionou para `/conta/painel/` sem erro 500.

As seguintes rotas foram abertas manualmente após a autenticação, sem submeter alterações: `/conta/painel/`, `/conta/perfil/`, `/conta/perfil/senha/`, `/conta/escola/` e `/conta/convidar/`. O logout em `/conta/sair/` foi confirmado e redirecionou para `/`. A landing pública também retornou normalmente. A consulta de logs do Render no intervalo do teste não encontrou registros com status 500.
