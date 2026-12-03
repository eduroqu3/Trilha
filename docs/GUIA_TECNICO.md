# Guia técnico — TRILHA

## Stack

Python 3.12, Django 5.2, PostgreSQL, templates Django, HTML, CSS e JavaScript.
Hospedagem Render com Gunicorn e WhiteNoise; emails transacionais via API do Brevo.
CSS usa Tailwind 4, com fonte em `static/src/input.css` e arquivo distribuível em
`static/css/app.css`.

## Banco

Acesso ao PostgreSQL apenas pelo backend Django via `DATABASE_URL` (Supabase Trilha,
ref `jgslsdtuzocjldwxnztw`); a aplicação não expõe chave Supabase no frontend.
SQLite, outro projeto Supabase e PostgreSQL do Render não são alternativas.

Models e migrations Django são a fonte exclusiva do schema. Tabelas de negócio têm
nomes físicos em português, agrupados por prefixos; as auxiliares do Django preservam
nomes convencionais. A migration `accounts.0006_alter_announcement_classrooms_and_more`
renomeia as tabelas sem apagar registros e foi aplicada ao Supabase em 03/12/2026.
Fotografia de 03/12/2026: 33 tabelas públicas (24 de negócio + 9 auxiliares do Django).

Tabelas de negócio:
- **Escola e acessos:** `escola_escolas`, `escola_usuarios`, `escola_turmas`,
  `escola_disciplinas`, `escola_matriculas`, `escola_vinculos_docencia`,
  `escola_convites`, `escola_registros_auditoria`.
- **Avaliações:** `avaliacao_periodos`, `avaliacao_perguntas`,
  `avaliacao_avaliacoes_docentes`, `avaliacao_participacoes`,
  `avaliacao_conjuntos_respostas`, `avaliacao_respostas`, `avaliacao_comentarios`,
  `avaliacao_controles_coordenacao`, `avaliacao_notas_coordenacao`.
- **Comunicação:** `comunicacao_devolutivas`, `comunicacao_mensagens_devolutiva`,
  `comunicacao_avisos`, `comunicacao_avisos_turmas`, `comunicacao_avisos_alunos`,
  `comunicacao_leituras_avisos`, `comunicacao_entregas_email`.

Última verificação documentada (03/12/2026): RLS desabilitado nas tabelas públicas.
Antes de qualquer acesso direto do navegador ao Supabase, revisar RLS e políticas;
mudanças de schema ou políticas devem ser versionadas em migrations Django.

Seed `accounts/management/commands/seed_synthetic_data.py` usa apenas dados sintéticos
e recusa execução fora de banco cujo nome começa com `test_` e de transação de teste.
Nunca executar seed ou testes com dados reais; a suíte cria e remove um banco
temporário no servidor configurado.

## Ambientes

- A conexão local aponta para o banco de produção. `migrate` altera o schema desse
  alvo; confirme `DATABASE_URL` e revise a migration antes de executar.
- Checks e testes locais:
  `python manage.py check --settings=config.settings.local` e
  `python manage.py test accounts --noinput --settings=config.settings.local`.
  Use `EMAIL_BACKEND=django.core.mail.backends.locmem.EmailBackend` para evitar envio real.
- O `build.sh` do Render executa checks e `collectstatic`, mas não aplica migrations.
- Startup no Render:
  `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --preload`.
- Variáveis obrigatórias: `DJANGO_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`,
  `CSRF_TRUSTED_ORIGINS`, `PUBLIC_BASE_URL`, `BREVO_API_KEY`, `DEFAULT_FROM_EMAIL`.
  Em produção, o backend de email é `accounts.email_backend.BrevoEmailBackend`.
- `DATABASE_CONN_MAX_AGE=300` no Render; padrão local 60. Se a URL usar o host
  direto `db.<ref>.supabase.co`, `config/settings/production.py` converte para o
  Session Pooler IPv4 (`aws-1-sa-east-1.pooler.supabase.com`, porta 5432, usuário
  `postgres.<ref>`); não montar endpoints manualmente.

## Segurança

Nunca registrar ou exportar segredos, `DATABASE_URL`, tokens ou dados pessoais.
A aplicação não expõe chave Supabase ao navegador; o backend Django é o único
cliente do banco. Após publicação autorizada, validar o estado real do serviço no
Render sem presumir que a versão local está no ar.

## Interface

Preservar a marca e os ativos existentes. Identidade em tons de creme, verde profundo,
verde escuro e mostarda; Fraunces para títulos, Manrope para corpo, navegação e botões.

| Token | Cor | Uso |
|---|---|---|
| `--cream` | `#FAF6EE` | fundo e texto sobre verde |
| `--sand` | `#F0E9DA` | seções alternadas |
| `--deep` | `#216B58` | marca, destaque, ação primária |
| `--dark` | `#243A31` | texto principal |
| `--pale` | `#DCE8D4` | cartões e realces |
| `--sage` | `#9DBBA1` | elementos secundários |
| `--mustard` | `#E6A447` | foco e acento (não como fundo dominante) |
| `--muted` | `#59685F` | texto de apoio |
| `--line` | `#D7D2C7` | divisórias |
| `--white` | `#FFFDF8` | superfícies elevadas |

Layout em duas colunas no desktop e empilhado no mobile, sem rolagem horizontal.
Na área interna, três zonas persistentes em telas amplas (conta, navegação lateral,
área produtiva); no mobile, navegação recolhível e área produtiva em largura total.
Container até 1192 px, margens móveis de 20 px (16 px até 420 px), corpo de 14–15 px.
Foco visível com `outline: 3px solid var(--mustard); outline-offset: 4px`.
Manter navegação por teclado, foco em menus/diálogos, skip link, suporte a
`prefers-reduced-motion`, alvos de toque legíveis, funções essenciais sem JavaScript
e critérios WCAG AA.