# Guia técnico — TRILHA

## Stack

- Python 3.12 e Django 5.2.
- PostgreSQL (Supabase Trilha, projeto `jgslsdtuzocjldwxnztw`) acessado apenas pelo backend via `DATABASE_URL`.
- Templates Django server-rendered, HTML, CSS e JavaScript sem framework de frontend.
- CSS com Tailwind 4 na fonte (`static/src/input.css`) e arquivo distribuível `static/css/app.css`; ajustes da área interna ficam em `static/css/workspace.css`.
- Render (web service free) com Gunicorn, WhiteNoise e build por `build.sh`.
- Email transacional pela API do Brevo (`accounts.email_backend.BrevoEmailBackend`).

## Estrutura

```text
accounts/                  # domínio, views, formulários, métricas, email e testes
  management/commands/     # seed_auth, seed_synthetic_data, send_trilha_reminders, check_*
  migrations/              # schema Django (0001–0011)
config/                    # settings (base/local/production), URLs raiz, WSGI e páginas de erro
templates/                 # base, landing, autenticação, área interna e emails
static/                    # css, js, img e fonte Tailwind
scripts/                   # captura e auditoria visual (Playwright)
capturas/                  # histórico visual; não é fonte de código
docs/                      # apenas este guia e o guia de produto
```

`accounts` concentra o domínio. `config/settings/local.py` usa o Supabase de testes e `production.py` aplica cookies seguros, HSTS e o Session Pooler IPv4 do Supabase quando necessário. O projeto não expõe chave Supabase ao navegador: o Django é o único cliente do banco.

## Ambiente local

1. Criar/ativar a venv e instalar dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

2. Copiar `.env.local.example` para `.env` e preencher `DATABASE_URL`, `DJANGO_SECRET_KEY`, `BREVO_API_KEY` e `DEFAULT_FROM_EMAIL`. O `.env` é ignorado pelo Git.
3. Aplicar migrations e subir o servidor:

```powershell
.\.venv\Scripts\python manage.py migrate --settings=config.settings.local
.\.venv\Scripts\python manage.py runserver --settings=config.settings.local
```

O servidor local fica em `http://127.0.0.1:8000`. O `runserver` recarrega templates e código automaticamente; dados alterados no banco aparecem na próxima requisição, sem reiniciar a aplicação.

## Banco e seed

- Models e migrations Django são a fonte do schema. A migration `0011_enable_row_level_security` habilita RLS nas tabelas públicas; não há políticas para `anon`/`authenticated`, então o acesso direto pelo navegador permanece bloqueado.
- O comando `check_rls --probe` valida RLS e lista políticas declaradas.
- O seed sintético só roda no banco de testes autorizado e exige confirmação explícita:

```powershell
.\.venv\Scripts\python manage.py seed_synthetic_data --reset-all `
  --confirm-project-ref jgslsdtuzocjldwxnztw --settings=config.settings.local
```

O reset preserva schema e `django_migrations`, recria os catálogos do Django e repopula a escola sintética com 14 usuários, 42 matrículas, seis avaliações docentes com seis respostas cada e seis notas da coordenação. O sétimo aluno permanece sem participação para testar os formulários sem reduzir os agregados.

Credenciais do seed (senha `Trilha`):

| Perfil | Email |
| --- | --- |
| Coordenação | `seed-coordenacao@example.test` |
| Professor | `seed-docente-1@example.test` … `seed-docente-6@example.test` |
| Aluno | `seed-aluno-1@example.test` … `seed-aluno-7@example.test` |

Contas administrativas de desenvolvimento são criadas por `seed_auth`; não fazem parte do seed sintético.

## Email

- Produção usa `EMAIL_BACKEND=accounts.email_backend.BrevoEmailBackend`, `BREVO_API_KEY`, `BREVO_API_URL=https://api.brevo.com/v3/smtp/email`, `DEFAULT_FROM_EMAIL` com remetente verificado no Brevo e `PUBLIC_BASE_URL` para montar links absolutos.
- Cada tentativa é registrada em `EmailDelivery` (tipo, destinatário, status, erro e data), o que permite acompanhar falhas sem expor conteúdo em logs.
- Em testes, use `EMAIL_BACKEND=django.core.mail.backends.locmem.EmailBackend` para não enviar mensagens reais.
- O comando `send_trilha_reminders` cobre abertura/encerramento de avaliações, devolutivas pendentes, moderação e avaliação da coordenação; `--dry-run` apenas contabiliza e `--school-id` limita a uma escola. O cron do Render deve executá-lo diariamente; ele ainda precisa ser criado no serviço.
- `check_reminder_health` resume último processamento, enviados, falhas, pendentes e duplicidades por escola.

## Deploy no Render

- Web service `Trilha` (`srv-dc81hol9el5s739hrv00`), branch `master`, auto-deploy por commit.
- Build: `bash build.sh` (checks e `collectstatic`, sem migrations).
- Start: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --preload`.
- Variáveis obrigatórias: `DJANGO_SETTINGS_MODULE`, `DJANGO_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `PUBLIC_BASE_URL`, `BREVO_API_KEY`, `DEFAULT_FROM_EMAIL`; `DATABASE_CONN_MAX_AGE=300`.
- O plano free hiberna a instância após inatividade: a primeira requisição pode levar vários segundos (cold start). Requisições seguintes são bem mais rápidas; isso não é regressão da aplicação.
- O `render.yaml` declara também o cron `trilha-lembretes`, mas ele ainda não existe na conta Render. Criá-lo exige as mesmas variáveis do web service.

## Testes e auditorias

```powershell
.\.venv\Scripts\python manage.py check --settings=config.settings.local
.\.venv\Scripts\python manage.py test --noinput --settings=config.settings.local
```

Fotografia de 05/12/2026: `check` sem apontamentos e 78 testes aprovados.

Scripts auxiliares (Playwright no `.venv`):

- `scripts/capture_ui.py` — capturas principais em 1440 e 360 px.
- `scripts/shot.py <largura> [--as email] [--password senha] <urls...>` — capturas pontuais.
- `scripts/audit_layout.py` — overflow horizontal e alvos de toque em 360 px.
- `scripts/audit_accessibility.py` — nomes acessíveis, labels, headings, foco e modais.

As imagens ficam em `capturas/` e são histórico visual, não fonte de verdade do código.

## Performance e resposta

- Evitar N+1: consultas de listas e painéis devem usar `select_related`/`prefetch_related` e agregações no banco.
- O Render roda em Ohio e o banco Supabase em São Paulo: cada ida ao banco custa cerca de 130 ms, então o tempo de tela acompanha o número de consultas. Priorizar a redução de consultas, não micro-otimizações de código.
- Resultados e meus resultados usam `answers_cache`/`metrics_from_cache` (`accounts/evaluation_metrics.py`): duas consultas carregam respostas e contagens de todos os ciclos comparados e o restante é agregado em memória. A tela de resultados caiu de 123 para 11 consultas e de 16 s para cerca de 1,7 s no Render.
- Painel da coordenação usa `school_dashboard_counts` (períodos, pessoas e comentários pendentes em uma consulta) e a comparação de ciclos reaproveita a lista de ciclos já carregada (`comparable_periods(..., periods=...)`).
- Assistente de ciclo: seleção de perguntas, situação de respostas e escola ficam em cache no objeto do ciclo durante a requisição (`period_selections`, `reset_period_cache` em `accounts/cycle_config.py`); os vínculos elegíveis são carregados uma vez e passados a `participant_groups`. Não usar `.count()` de manager relacionado dentro de laço em template: com `prefetch_related`, usar `|length` sobre `.all`.
- Listas extensas usam paginação no cliente com `data-paginated-list`; filtros e ordenação são locais e não recarregam a página.
- Ações usam POST + redirect + `django.contrib.messages`; o Django devolve o estado atualizado na própria navegação, sem exigir reinício de servidor ou limpeza de cache.
- O seed altera o banco diretamente; como o Django lê o banco a cada requisição, a interface reflete os dados novos imediatamente.
- `DATABASE_CONN_MAX_AGE` reduz o custo de novas conexões; no Render o pooler do Supabase evita problemas de IPv6 e `CONN_HEALTH_CHECKS` descarta conexões ociosas já encerradas, sem exigir reinício do serviço.
- WhiteNoise serve os estáticos com cache; não editar `staticfiles/` (saída de build).
- Ao investigar lentidão, medir TTFB e tempo de render por página antes de alterar código; cold start do plano free é o principal fator externo.

## Segurança

- Nunca versionar `.env`, tokens, `DATABASE_URL` ou dados pessoais.
- Em produção, `accounts.hashers.TrilhaPBKDF2PasswordHasher` usa 600.000 iterações (recomendação OWASP para PBKDF2-SHA256) porque o CPU compartilhado do plano free do Render tornava o padrão de 1.000.000 lento demais; hashes antigos são atualizados no login.
- Cookies seguros, CSRF, HSTS e redirect HTTPS ficam ativos em `production.py`.
- O modo demonstrativo é exclusivo de administradores e registra a troca de sessão; encerrar o modo restaura a conta original.
- Acesso cruzado entre escolas deve continuar retornando 404/ausência de dados.

## Interface

Identidade atual: fundo creme claro `#FAF6EE`, superfícies marfim `#FFFDF8`, verde escuro `#243A31`, verde `#216B58`, dourado `#E6A447`, areia `#F0E9DA`, texto `#59685F` e linhas `#D7D2C7`. Cartões de métricas usam verde pálido e acento dourado; cartões internos têm sombra verde-clara visível. Títulos em Fraunces, corpo e controles em Manrope.

- Área interna em três zonas no desktop (conta, navegação lateral, conteúdo) e empilhada no mobile.
- Componentes compartilhados: `internal_base.html`, `_internal_nav.html`, `modal.js`, `toasts.js`, `password-toggle.js`, `list-navigation.js`.
- Badges de status e papel usam pill branca com ponto colorido; ações primárias em verde, destrutivas em vermelho.
- Páginas de erro (`403`, `404`, `500`) estendem `accounts/error_base.html` e `error.css`; só aparecem com `DEBUG=False`.
