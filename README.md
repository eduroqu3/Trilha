# TRILHA — sistema de escuta pedagógica

Aplicação Django em português brasileiro para apoiar ciclos de escuta pedagógica. O estado atual inclui landing page, autenticação, cadastro inicial de escola, convites, ativação, redefinição de senha e gestão básica da escola. Questionários, ciclos, respostas agregadas e devolutivas ainda estão em implementação.

## Prioridades do projeto

O TRILHA prioriza uma experiência rápida e estável, especialmente na aplicação hospedada, com respostas ágeis nas ações mais usadas. Cada evolução deve preservar privacidade, anonimato, proteção dos dados importantes e uma experiência acessível. Antes de entregar uma mudança, o fluxo afetado deve ser testado tanto tecnicamente quanto, quando aplicável, por uma simulação manual do uso real.

## Stack e arquitetura

- Python 3.12.11 (`.python-version`), Django 5.2.19 e templates Django.
- HTML, CSS/JavaScript e Tailwind CSS 4.3.5; o CSS distribuível já está compilado em `static/css/`.
- PostgreSQL do projeto Supabase **Trilha**, ref `jgslsdtuzocjldwxnztw`, sempre por `DATABASE_URL`.
- Gunicorn + WhiteNoise no Render Web Service; `runserver` apenas local.
- Email local e produção usam a API HTTPS do Brevo com templates texto/HTML e links derivados de `PUBLIC_BASE_URL`; o remetente Gmail é verificado no Brevo.
- Monólito Django modular. Não introduzir API REST, Celery, Redis, Channels ou microsserviços sem necessidade comprovada.

O servidor valida sessão, permissões, escopo escolar, dados e CSRF. Models e migrations Django versionadas são a fonte de verdade do schema. O frontend não acessa o banco nem usa chave Supabase.

Cadastro, ativação, redefinição e troca de senha usam a mesma política forte: mínimo de oito caracteres, bloqueio de senhas comuns, somente numéricas e muito semelhantes aos dados da conta.

## Ambiente local

O ambiente local usa `config.settings.local`, carrega `.env` e exige a URL PostgreSQL do Supabase Trilha. **Não usar SQLite**, inclusive para checks e testes.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# copie .env.local.example para .env e preencha DATABASE_URL e BREVO_API_KEY sem expor os valores
python manage.py check --settings=config.settings.local
python manage.py test accounts --noinput --settings=config.settings.local
python manage.py runserver
```

Abra `http://127.0.0.1:8000/`. O ambiente local usa o mesmo backend Brevo API da produção e envia emails reais. Configure `BREVO_API_KEY` com a chave da API e `DEFAULT_FROM_EMAIL` com o remetente verificado antes de iniciar o servidor. Para testar a aplicação sem envio real, use explicitamente `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` no `.env`. Para testar a conexão do banco sem escrita:

```powershell
python manage.py shell --settings=config.settings.local -c "from django.db import connection; connection.ensure_connection(); print(connection.vendor)"
```

O banco de testes do Django deve ser derivado da conexão PostgreSQL configurada e conter somente dados sintéticos. Não executar migrations ou alterar dados de produção sem autorização explícita.

## Render e produção

Fluxo hospedado: navegador HTTPS → Render/Gunicorn → Django → PostgreSQL Supabase. WhiteNoise serve os estáticos coletados; o filesystem do Render é efêmero e não deve receber uploads persistentes.

O Render usa `config.settings.production`, exige `DJANGO_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS`, ativa HTTPS e cookies seguros e transforma a conexão direta `db.<ref>.supabase.co` no Session Pooler IPv4 oficial em produção quando necessário. A variável efetiva `DATABASE_CONN_MAX_AGE` é 300 s.

**Build:**

```bash
bash build.sh
```

O build instala dependências, executa `check --deploy` e `collectstatic --no-input`. Ele não executa migrations.

**Start:**

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --preload
```

A operação prioriza velocidade e estabilidade hospedadas: consultas sem redundância, conexões reutilizadas, estáticos comprimidos/versionados, logs sem dados sensíveis e medição das rotas críticas. O plano gratuito do Render pode suspender o serviço após inatividade e acrescentar cold start; isso deve ser considerado nas medições.

Variáveis reais ficam no cofre do Render, e as locais ficam somente no `.env` ignorado pelo Git. Nunca versione ou compartilhe `.env` preenchido, `DATABASE_URL`, chave, token ou resposta de usuário. Local e produção usam `EMAIL_BACKEND=accounts.email_backend.BrevoEmailBackend`, `BREVO_API_URL=https://api.brevo.com/v3/smtp/email`, `BREVO_API_KEY` como segredo e `DEFAULT_FROM_EMAIL` com um remetente verificado. `PUBLIC_BASE_URL` deve apontar para `http://127.0.0.1:8000` localmente e para o domínio Render ou próprio em HTTPS na produção. A troca futura da conta remetente não exige alteração de código: basta verificar o novo endereço no Brevo e substituir `DEFAULT_FROM_EMAIL`. O backend registra apenas tipo, resultado e quantidade técnica; não registra destinatários, conteúdo, senhas, tokens ou credenciais.

Na troca do Gmail SMTP pelo Brevo em produção, a publicação do código deve acontecer junto com a configuração do ambiente: definir `BREVO_API_KEY` e `EMAIL_BACKEND=accounts.email_backend.BrevoEmailBackend` e remover `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_PORT` e `EMAIL_USE_TLS`. O `check --deploy` do build falha se o backend for o Brevo e `BREVO_API_KEY` estiver ausente; manter o backend SMTP antigo faria o serviço continuar enviando pelo Gmail. A chave criada no Brevo deve ter acesso apenas a emails transacionais.

## Organização do repositório

```text
accounts/              usuários, escola, convites, autenticação e migrations
config/                settings base/local/production, URLs e WSGI
templates/             templates Django
static/                fontes e artefatos estáticos versionados
build.sh               build do Render
render.yaml            configuração declarativa do Web Service
requirements.txt       dependências fixadas
docs/                  quatro referências fixas, por assunto
```

`staticfiles/`, `.venv/`, `__pycache__/`, `.env` e bancos SQLite locais são ignorados pelo Git. O CSS fonte fica em `static/src/input.css`; somente CSS, imagens e JavaScript distribuíveis entram na coleta.

## Qualidade e segurança

O servidor deve proteger sessão, permissões, escopo escolar e CSRF. Dados importantes devem ser protegidos em trânsito e em repouso conforme a configuração do ambiente; não compartilhar credenciais, dados pessoais, respostas ou informações que possam identificar estudantes. O anonimato das respostas deve ser preservado desde a participação até os resultados agregados.

Toda alteração deve receber as verificações adequadas ao risco: testes focados para código, validação de configuração para deploy, revisão visual para interface e simulação manual do fluxo real quando houver impacto na experiência do usuário. A entrega deve informar claramente o que foi e não foi verificado.

## Documentação fixa

Leia apenas o documento pertinente à tarefa:

- [`docs/GUIA_CONFIGURACAO_AMBIENTE.md`](docs/GUIA_CONFIGURACAO_AMBIENTE.md): workspace, fontes, permissões, conectores e operação do agente.
- [`docs/SISTEMA_INTERNO.md`](docs/SISTEMA_INTERNO.md): objetivo, papéis, fluxos, privacidade e estado do produto.
- [`docs/CONEXAO_SUPABASE.md`](docs/CONEXAO_SUPABASE.md): PostgreSQL, Supabase, migrations e verificações de conexão.
- [`docs/IDENTIDADE_VISUAL.md`](docs/IDENTIDADE_VISUAL.md): marca, interface, acessibilidade e tom de voz.

O README é a documentação operacional viva e deve ser atualizado quando o código, o ambiente ou o comportamento de deploy mudar. Os documentos em `docs/` são referências estáveis e só mudam quando uma regra ou decisão correspondente mudar.
