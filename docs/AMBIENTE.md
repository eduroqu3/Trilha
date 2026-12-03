# Ambiente e operação

## Stack vigente

- Python 3.12.11 (`.python-version`) e Django 5.2.19.
- PostgreSQL com `psycopg` 3.2.13; conexão por `DATABASE_URL`.
- Templates Django, HTML, CSS e JavaScript. Tailwind CSS 4.3.5: fonte em `static/src/input.css`, CSS distribuível compilado em `static/css/app.css`.
- Gunicorn 23.0.0 e WhiteNoise 6.9.0 no Render.
- Email transacional pelo backend Django da API HTTPS do Brevo.

## Mapa do repositório

| Caminho | Responsabilidade |
|---|---|
| `accounts/` | autenticação, usuários, escola, convites, formulários, views e migrations. |
| `config/settings/base.py` | configuração comum, PostgreSQL, email e estáticos. |
| `config/settings/local.py` | carrega `.env` e configura desenvolvimento local. |
| `config/settings/production.py` | exigências de produção, HTTPS e conversão do host Supabase direto para o pooler IPv4. |
| `templates/`, `static/` | templates e fontes/arquivos estáticos versionados. |
| `build.sh` | instala requisitos, executa `check --deploy` e `collectstatic`; não roda migrations. |
| `render.yaml` | serviço Render, comandos e nomes de variáveis. |
| `requirements.txt`, `.python-version` | dependências e versão do Python. |
| `.env.local.example`, `.env.render.example` | modelos sem credenciais para os ambientes local e Render. |

## Desenvolvimento local

No PowerShell, crie o ambiente, instale dependências, copie `.env.local.example` para `.env` e preencha os valores secretos localmente:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.local.example .env }
python manage.py check --settings=config.settings.local
python manage.py test accounts --noinput --settings=config.settings.local
python manage.py runserver
```

`DATABASE_URL` deve apontar para o Supabase Trilha autorizado; a conexão da aplicação é com o banco de produção. Testes e migrations seguem a autorização e os procedimentos de `BANCO_DADOS.md`. Use o servidor e os checks locais como validação padrão. O ambiente local usa o mesmo backend Brevo da produção e pode enviar emails reais. Para testes que não devem enviar email, configure explicitamente `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`; não use essa substituição em produção.

## Render e produção

O Render executa `bash build.sh` e inicia:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --preload
```

Durante o desenvolvimento, valide primeiro no servidor local e não dependa de commit ou auto-deploy no Render. Após subir alterações autorizadas ao repositório, faça uma verificação rápida da aplicação hospedada e confirme os fluxos afetados.

São obrigatórios: `DJANGO_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `PUBLIC_BASE_URL` HTTPS, `BREVO_API_KEY` e `DEFAULT_FROM_EMAIL`. `EMAIL_BACKEND` deve ser `accounts.email_backend.BrevoEmailBackend`; `DATABASE_CONN_MAX_AGE` é 300 s no Render. Valores reais ficam nas variáveis secretas do serviço, nunca neste repositório.

Se a URL de produção usar o host direto `db.<ref>.supabase.co`, `config/settings/production.py` converte-o para o Session Pooler IPv4 oficial `aws-1-sa-east-1.pooler.supabase.com`, porta 5432 e usuário `postgres.<ref>`. Não monte endpoints manualmente. O plano gratuito do Render pode suspender o serviço inativo e causar cold start.

## Conectores e credenciais

| Serviço | Acesso e limite |
|---|---|
| GitHub | Confirme autenticação e escopo antes de ler/operar; use somente `eduroqu3/TrilhaAtual`. Escritas seguem `AGENTE.md`. |
| Render | Use o conector autenticado e um `workspaceId` confirmado. Leituras de serviço, logs e métricas podem ser feitas dentro do escopo; alterações/deploy seguem `AGENTE.md`. |
| Supabase | Use somente Trilha (`jgslsdtuzocjldwxnztw`); a aplicação conecta ao banco de produção por PostgreSQL e `DATABASE_URL`. Testes, migrations e alterações seguem `BANCO_DADOS.md`; a estrutura da aplicação é gerida por migrations Django. |
| Brevo | A aplicação envia por `https://api.brevo.com/v3/smtp/email`; `BREVO_API_KEY` vem apenas do segredo do ambiente. O remetente `DEFAULT_FROM_EMAIL` deve estar verificado. Envio real exige autorização conforme `AGENTE.md`. |

O `.env` local é ignorado pelo Git; em produção, segredos ficam no cofre de variáveis do Render. Nunca registre ou compartilhe `DATABASE_URL`, chaves, tokens, senhas, conteúdo de email ou dados pessoais. Se um conector/API estiver indisponível, informe a limitação e não afirme que a operação foi verificada.
