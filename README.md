# TRILHA — sistema de escuta pedagógica

Aplicação Django em português brasileiro para apoiar ciclos de escuta pedagógica. O repositório já contém landing page, autenticação, cadastro inicial de escola, convites, ativação, redefinição de senha e gestão básica da escola. Questionários, ciclos, respostas agregadas e devolutivas ainda estão em implementação conforme [`docs/SISTEMA_INTERNO.md`](docs/SISTEMA_INTERNO.md).

## Stack

- Python 3.12
- Django 5.2
- Templates Django, HTML, CSS e JavaScript
- Tailwind CSS 4.3.5
- PostgreSQL no Supabase Trilha via `DATABASE_URL`
- Gunicorn e WhiteNoise para produção
- Render como hospedagem inicial
- Resend via API HTTPS para emails transacionais

O planejamento consolidado de pastas, banco, deploy, variáveis e email está em [`docs/PLANO_ARQUITETURA_DEPLOY_EMAIL.md`](docs/PLANO_ARQUITETURA_DEPLOY_EMAIL.md).

## Requisitos

- Python 3.12
- Dependências fixadas em `requirements.txt`
- `.env` local baseado em `.env.example`

## Executar localmente

No Windows, usando PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py runserver
```

Em Linux ou macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py runserver
```

Abra `http://127.0.0.1:8000/`. O backend local usa o email de console quando configurado, portanto mensagens são exibidas no terminal e não enviadas a destinatários reais.

## CSS

`static/css/app.css` é o arquivo compilado, versionado e servido pelo Django; a fonte é `static/src/input.css`. Para regenerar o CSS, use o executável standalone Tailwind CSS v4.3.5 apropriado ao sistema. Exemplo para Linux x86_64:

```bash
curl -fL https://github.com/tailwindlabs/tailwindcss/releases/download/v4.3.5/tailwindcss-linux-x64 -o /tmp/tailwindcss
chmod +x /tmp/tailwindcss
/tmp/tailwindcss -i static/src/input.css -o static/css/app.css --minify
```

## Produção

O deploy previsto usa Render Web Service. O build instala dependências, executa `check --deploy` e coleta estáticos; migrations não são aplicadas automaticamente nesta fase para evitar alteração não autorizada no banco de produção.

Build command:

```bash
bash build.sh
```

Start command:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
```

O banco continua no projeto Supabase Trilha. Configure as variáveis do Render conforme [`render.env.example`](render.env.example) e [`render.yaml`](render.yaml). Segredos ficam nas variáveis de ambiente da hospedagem; nunca versione `.env` preenchido ou credenciais.

As configurações são separadas em `config/settings/local.py` e `config/settings/production.py`. O ambiente local carrega `.env`; o ambiente de produção exige `DJANGO_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS`, sem fallback inseguro.

## Documentação

Consulte somente o guia pertinente:

- [`docs/PLANO_ARQUITETURA_DEPLOY_EMAIL.md`](docs/PLANO_ARQUITETURA_DEPLOY_EMAIL.md): arquitetura final prevista, banco, hospedagem, build, variáveis e email.
- [`docs/SISTEMA_INTERNO.md`](docs/SISTEMA_INTERNO.md): requisitos, papéis, fluxos, privacidade e estado do produto.
- [`docs/IDENTIDADE_VISUAL.md`](docs/IDENTIDADE_VISUAL.md): marca, design, acessibilidade e tom de voz.
- [`docs/CONEXAO_SUPABASE.md`](docs/CONEXAO_SUPABASE.md): PostgreSQL, Supabase, migrations e conexão Django.
- [`docs/GUIA_CONFIGURACAO_AMBIENTE.md`](docs/GUIA_CONFIGURACAO_AMBIENTE.md): escopo, ambiente, deploy e regras de operação.
- [`render.env.example`](render.env.example): checklist de variáveis para o painel do Render.
- [`docs/INCIDENTE_ERRO_500_RENDER.md`](docs/INCIDENTE_ERRO_500_RENDER.md): diagnóstico e correção do erro 500 no primeiro deploy.
