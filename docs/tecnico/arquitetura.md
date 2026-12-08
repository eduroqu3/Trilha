# Arquitetura

O TRILHA é uma aplicação web monolítica em Python/Django, com páginas renderizadas no servidor e uma camada de JavaScript e CSS sem framework de frontend. O Django concentra autenticação, autorização, regras de negócio, processamento das avaliações, moderação, relatórios e envio de emails.

## 1. Stack

| Camada | Tecnologia | Origem |
| --- | --- | --- |
| Linguagem | Python 3.12 | `.python-version` |
| Framework web | Django 5.2.19 | `requirements.txt` |
| Banco | PostgreSQL no Supabase | variável `DATABASE_URL` |
| Conexão | `dj-database-url` + `psycopg` 3 | `config/settings/base.py` |
| Servidor de aplicação | Gunicorn (WSGI) | `render.yaml` |
| Arquivos estáticos | WhiteNoise com manifest e compressão | `config/settings/base.py` |
| Email | API do Brevo | `accounts/email_backend.py` |
| QR Code | `segno` | `accounts/presentation.py` |
| Senhas | Argon2id em todos os ambientes, com PBKDF2 como fallback | `accounts/hashers.py` |
| Frontend | Templates Django, CSS próprio e JavaScript sem framework | `templates/`, `static/` |
| Hospedagem | Render Web Service | `render.yaml` |

O navegador conversa apenas com rotas Django e recebe HTML; não existe API REST pública nem acesso do cliente ao banco.

## 2. Fluxo de uma requisição

```text
Navegador
  → Gunicorn / WSGI (config/wsgi.py)
    → config/urls.py (landing, /conta/, /admin/)
      → views da app accounts
        → formulários e regras de domínio
          → ORM Django → PostgreSQL (Supabase)
        → templates + static
  ← HTML renderizado (com mensagens, formulários e JSON de filtros quando aplicável)
```

1. `config/urls.py` atende a landing page em `/`, a área interna em `/conta/`, o admin do Django em `/admin/` e uma rota final que garante a página 404 na identidade visual.
2. As rotas de `/conta/` estão em `accounts/urls.py`, com `app_name = "accounts"`, e são referenciadas por nome (`{% url 'accounts:dashboard' %}`).
3. Cada view valida sessão, papel e escola antes de consultar o banco.
4. As consultas usam `select_related`, `prefetch_related` e agregações para evitar consultas N+1 nas telas de resultados.

## 3. Módulos da aplicação

| Arquivo | Responsabilidade |
| --- | --- |
| `accounts/models.py` | Entidades, restrições, tabelas físicas e regras de autorização no modelo |
| `accounts/views.py` | Autenticação, cadastro, perfil, escola, estrutura e gestão escolar |
| `accounts/coordinator_views.py` | Usuários, ciclos (assistente), resultados, moderação e convites |
| `accounts/evaluation_views.py` | Respostas dos estudantes, resultados do professor e avaliação da coordenação |
| `accounts/communication_views.py` | Avisos, leituras, devolutivas e mensagens |
| `accounts/admin_views.py` | Administração global, aprovação de escolas e modo demonstrativo |
| `accounts/presentation.py` e `presentation_views.py` | Atividade de apresentação por QR Code, com estado assinado na sessão |
| `accounts/results_panel.py` | Painel analítico com as seis leituras e filtros |
| `accounts/evaluation_metrics.py` | Métricas agregadas, limiar de divulgação e comparações |
| `accounts/report_exports.py` | Exportações CSV e PDF |
| `accounts/cycle_config.py` | Regras do assistente de ciclos e seleção de perguntas |
| `accounts/email_backend.py` | Backend de email pela API do Brevo |
| `accounts/email_notifications.py` | Envio idempotente de avisos transacionais |
| `accounts/middleware.py` | Encerramento de sessões inválidas e troca obrigatória de senha |
| `accounts/hashers.py` | Hashers de senha com parâmetros adequados a CPU compartilhada |
| `accounts/forms.py` | Formulários e validações |
| `accounts/utils.py` | Funções compartilhadas (convites, links assinados e auditoria) |
| `accounts/management/commands/` | `seed_synthetic_data`, `seed_auth` e `check_rls` |

A pasta `accounts/migrations/` é a fonte de verdade do schema; `accounts/tests.py`, `test_presentation.py` e `test_seed_synthetic_data.py` cobrem domínio, apresentação e seed.

## 4. Configurações

O projeto separa quatro conjuntos de configuração em `config/settings/`:

| Módulo | Uso | Características |
| --- | --- | --- |
| `base.py` | Comum a todos | Apps, middleware, templates, banco, email, hashers de senha, idioma `pt-br` e fuso `America/Sao_Paulo` |
| `local.py` | Desenvolvimento | Carrega `.env`, `DEBUG=True`, hosts e origens HTTP locais, estáticos sem manifest |
| `demo.py` | Capturas e demonstrações | Herda o local, força email no console e recusa banco que não seja local |
| `production.py` | Render | Exige `DATABASE_URL`, HTTPS, cookies seguros, HSTS e backend Brevo |

O módulo padrão é definido por `DJANGO_SETTINGS_MODULE`; `manage.py` usa `config.settings.local` quando a variável não está definida.

## 5. Middleware

- `SessionGuardMiddleware` encerra a sessão quando o acesso deixa de ser válido (escola desativada, conta bloqueada) e devolve a pessoa ao login.
- `RequirePasswordChangeMiddleware` restringe sessões com credencial provisória às telas de troca de senha e saída.

## 6. Frontend

- `templates/base.html` é a casca pública (landing e autenticação).
- `templates/accounts/internal_base.html` é a casca da área interna, com cartão da conta, navegação por papel e área de conteúdo.
- `templates/accounts/_*.html` são parciais reutilizados (navegação, painéis de resultados, moderação, avisos flutuantes).
- `static/css/` reúne os estilos por contexto: `app.css` (público), `auth.css` (autenticação), `workspace.css` (área interna), `results.css` (painel analítico), `apresentacao.css` e `error.css`.
- `static/js/` reúne comportamentos pontuais: filtros do painel, navegação por listas, modais, moderação, avisos flutuantes, alternância de senha e ajuda contextual.

O CSS é servido como arquivo estático: não há etapa de compilação no build.

## 7. Segurança

- Todas as rotas internas exigem autenticação; o papel e a escola são conferidos em cada view.
- O banco é acessado somente pelo backend, com RLS habilitado nas tabelas (ver [Modelo de dados](modelo-de-dados.md)).
- Em produção: redirecionamento HTTPS, cookies seguros, HSTS, `SECURE_CONTENT_TYPE_NOSNIFF` e `X_FRAME_OPTIONS: DENY`.
- Senhas usam Argon2id; convites e confirmações usam tokens assinados com validade de três dias.
- Ações administrativas e trocas de sessão são registradas em `AuditLog`.
- Emails transacionais registram estado por pessoa e evento, sem expor conteúdo em log.

A configuração de produção é validada na importação: sem `DATABASE_URL`, `ALLOWED_HOSTS`, `PUBLIC_BASE_URL`, `CSRF_TRUSTED_ORIGINS` e `BREVO_API_KEY`, a aplicação não inicia.
