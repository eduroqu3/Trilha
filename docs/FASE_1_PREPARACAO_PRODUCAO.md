# Fase 1 — preparação para produção

## O que foi implementado

- Gunicorn foi adicionado ao `requirements.txt` e o WSGI de produção usa `config.settings.production`.
- WhiteNoise foi adicionado ao `requirements.txt`, incluído no middleware e configurado com `CompressedManifestStaticFilesStorage` em produção.
- Python foi fixado em `3.12.11` no arquivo `.python-version`, evitando que o Render escolha automaticamente Python 3.14.
- `psycopg[binary]` está fixado em `3.2.13`, versão compatível com o ambiente Python definido para o deploy.
- As configurações foram separadas em:
  - `config/settings/base.py`: configuração compartilhada.
- `config/settings/local.py`: `.env`, debug, PostgreSQL Supabase obrigatório, email de console e armazenamento estático simples.
  - `config/settings/production.py`: produção no Render, sem fallback de segredo, banco obrigatório, hosts explícitos, HTTPS e cookies seguros.
- O ambiente local usa `config.settings.local`; o Gunicorn usa `config.settings.production`.
- `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS` são listas configuráveis por variáveis separadas por vírgula.
- `DJANGO_SECRET_KEY` é obrigatório em produção. Não existe fallback de chave inseguro.
- `DATABASE_URL` é obrigatório em produção e no ambiente local, usando PostgreSQL Supabase com SSL.
- `static/src/` foi excluído da coleta porque contém fonte Tailwind não compilado. Apenas CSS, imagens e JavaScript distribuíveis são coletados.
- `build.sh` foi criado para instalar dependências, executar `check --deploy` e executar `collectstatic --no-input`.
- `render.yaml` foi criado com build command, start command e a lista de variáveis esperadas.
- `.env.example` documenta o ambiente local e `render.env.example` documenta o cadastro no painel do Render.

## Comandos

### Local — PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver
```

Abra `http://127.0.0.1:8000/`. O `manage.py` seleciona `config.settings.local` por padrão e o email continua sendo exibido no terminal nesta fase.

Os checks e testes do projeto devem usar a `DATABASE_URL` PostgreSQL do projeto Supabase Trilha já configurada no `.env`:

```powershell
python manage.py check --settings=config.settings.local
python manage.py test accounts --noinput --settings=config.settings.local
```

### Render

**Build command**

```bash
bash build.sh
```

O script executa:

```bash
python -m pip install -r requirements.txt
python manage.py check --deploy
python manage.py collectstatic --no-input
```

**Start command**

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
```

Migrations não são aplicadas automaticamente pelo build desta fase. Aplicá-las no banco de produção exige revisão e autorização explícita.

## Variáveis do Render

Cadastre as variáveis do arquivo [`render.env.example`](../render.env.example) no Web Service do Render. Os valores reais não devem ser colocados no Git.

Preencha especialmente:

- `DJANGO_SECRET_KEY`: gere uma chave longa e aleatória.
- `ALLOWED_HOSTS`: inclua o host `seu-servico.onrender.com` e eventual domínio próprio, sem `*`.
- `CSRF_TRUSTED_ORIGINS`: use as origens completas com `https://`.
- `DATABASE_URL`: cole somente no campo protegido do Render a URL do projeto Supabase Trilha.
- `DEFAULT_FROM_EMAIL`: nesta fase é apenas configuração; o backend real Resend fica para a fase 2.
- `PUBLIC_BASE_URL`: URL pública efetiva do serviço.

O Render deve usar `DJANGO_SETTINGS_MODULE=config.settings.production` e `DEBUG=False`.

## O que foi verificado

- `python manage.py check --settings=config.settings.local`: passou.
- `python manage.py check --deploy --settings=config.settings.production`: executado com valores sintéticos e sem conexão ao banco real; passou com um aviso opcional sobre `SECURE_HSTS_PRELOAD`.
- `collectstatic --no-input` em produção: passou, com manifesto WhiteNoise gerado.
- `python manage.py shell --settings=config.settings.local -c "...ensure_connection()..."`: conexão PostgreSQL Supabase confirmada.
- `python manage.py test accounts --noinput --settings=config.settings.local`: 7 testes passaram usando o banco de testes PostgreSQL derivado da conexão Supabase.
- `git diff --check`: sem erros de whitespace.

Não foram executados migrations no banco de produção, criados serviços no Render ou feitas publicações externas. O teste usou o banco de testes separado do PostgreSQL Supabase; isso preserva o banco de produção.

## O que ainda precisa ser feito manualmente

1. Confirmar ou criar o Web Service no Render ligado ao repositório e à branch desejada.
2. Cadastrar no painel do Render os valores reais das variáveis, principalmente `DJANGO_SECRET_KEY` e `DATABASE_URL`.
3. Confirmar o host gerado pelo Render e atualizar `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` e `PUBLIC_BASE_URL`.
4. Decidir e autorizar separadamente a execução de `python manage.py migrate` no banco de produção.
5. Fazer um deploy e consultar os logs do build e do processo Gunicorn.
6. Depois do deploy, abrir a URL pública, verificar a landing page, login, arquivos CSS/imagens e o redirecionamento HTTPS.

A entrega real de emails ainda não está nesta fase: convites e redefinição continuam usando o backend configurado. Para envio real será necessário implementar o backend Resend, verificar um domínio e cadastrar `RESEND_API_KEY` na fase 2.
