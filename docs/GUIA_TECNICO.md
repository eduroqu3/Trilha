# Guia técnico — TRILHA

## Stack

Python 3.12, Django 5.2, PostgreSQL, templates Django, HTML, CSS e JavaScript.
Hospedagem Render com Gunicorn e WhiteNoise; emails transacionais via API do Brevo.
CSS usa Tailwind 4, com fonte em `static/src/input.css` e arquivo distribuível em
`static/css/app.css`.

## Estrutura do projeto

Árvore funcional dos diretórios e arquivos versionados (o inventário abaixo resume
as classes de templates e imagens, sem listar arquivos gerados):

```text
.
├── accounts/                         # Aplicação Django e regras de negócio
│   ├── admin.py, apps.py, models.py   # Administração Django, configuração e modelos
│   ├── admin_views.py                 # Painel do superusuário (escolas, notas, demonstração)
│   ├── views.py, coordinator_views.py, evaluation_views.py, communication_views.py
│   ├── forms.py, urls.py, middleware.py, utils.py
│   ├── evaluation_metrics.py, report_exports.py
│   ├── email_backend.py, email_notifications.py
│   ├── tests.py, test_seed_synthetic_data.py
│   ├── management/commands/           # seed_auth, seed_synthetic_data, send_trilha_reminders
│   └── migrations/                    # histórico do schema Django (0001–0007)
├── config/                            # Projeto Django e configuração de execução
│   ├── settings/                      # base, local e production
│   ├── urls.py, views.py, wsgi.py
├── docs/                              # Orientações, guias e plano já existente
│   ├── GUIA_PRODUTO.md, GUIA_TECNICO.md, PLANO_ALTERACOES.md
│   └── img_ref/                       # 14 capturas de referência do sistema legado
├── static/                            # Arquivos estáticos de autoria
│   ├── css/                            # app.css, auth.css, workspace.css
│   ├── img/                            # marca, ilustrações e favicon
│   ├── js/                             # password-toggle.js, modal.js, user-filter.js e toasts.js
│   └── src/input.css                  # fonte Tailwind de app.css
├── templates/                         # Templates HTML Django
│   ├── accounts/                      # telas internas por perfil, autenticação e emails
│   ├── registration/                  # fluxos de redefinição/troca de senha
│   ├── 403.html, 404.html, 500.html   # páginas de erro com a identidade TRILHA
│   ├── base.html, landing.html
├── .env.local.example, .env.render.example
├── .gitignore, .python-version, requirements.txt
├── manage.py, build.sh, render.yaml, README.md
```

`accounts` concentra domínio, persistência, autorização, formulários, views e comandos;
`config` compõe settings, URLs raiz e entrada WSGI. `templates` contém a apresentação
server-rendered, enquanto `static` mantém fontes, estilos, scripts e imagens. `docs`
guarda a documentação do projeto e as referências visuais já existentes. `manage.py`,
`requirements.txt`, `build.sh` e `render.yaml` apoiam execução, dependências, build e
hospedagem. Os arquivos `.env.*.example` são modelos sem segredos; o `.env` real é
local e ignorado pelo Git.

`.venv/`, `.manus/`, `__pycache__/` e `staticfiles/` são diretórios locais/gerados,
ignorados ou não versionados; não fazem parte da árvore-fonte. `staticfiles/` é o
destino coletado em build, não a fonte de edição. O projeto não mantém subárvore de
templates dentro de `accounts`; os templates usados estão em `templates/`.

## Banco

Acesso ao PostgreSQL apenas pelo backend Django via `DATABASE_URL` (Supabase Trilha,
ref `jgslsdtuzocjldwxnztw`); a aplicação não expõe chave Supabase no frontend. Esse
projeto é dedicado exclusivamente a testes e dados sintéticos/temporários; não é banco
de produção nem deve receber dados pessoais reais. SQLite, outro projeto Supabase e
PostgreSQL do Render não são alternativas para a aplicação local.

Models e migrations Django são a fonte exclusiva do schema. Tabelas de negócio têm
nomes físicos em português, agrupados por prefixos; as auxiliares do Django preservam
nomes convencionais. A migration `accounts.0006_alter_announcement_classrooms_and_more`
renomeia as tabelas sem apagar registros e foi aplicada ao Supabase em 03/12/2026.
A migration `accounts.0007_alter_evaluationperiod_options_and_more` acrescenta o fluxo
de aprovação de escolas (`approval_status`, `approved_at`, `approved_by`, `review_note`),
as preferências de lembrete (`reminders_enabled`, `reminder_days_before`,
`last_reminder_run_at`) e o papel `admin`; foi aplicada ao Supabase em 04/12/2026.
Fotografia de 04/12/2026: 33 tabelas públicas (24 de negócio + 9 auxiliares do Django).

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

Verificação de 03/12/2026: RLS desabilitado nas 33 tabelas públicas; o Supabase marca
isso como alerta crítico porque clientes `anon`/`authenticated` podem ler ou alterar
linhas se usarem uma chave cliente. O TRILHA usa o banco pelo backend Django e não expõe
chave Supabase no frontend; ainda assim, não habilitar acesso direto do navegador antes
de desenhar e testar políticas. Ativar RLS sem políticas pode bloquear esse acesso.
Mudanças de schema ou políticas devem ser versionadas em migrations Django.

Por padrão, `seed_synthetic_data` só roda em banco de teste `test_`, dentro de transação,
e remove apenas os registros sintéticos reservados pelo próprio seed. Para repor o
Supabase Trilha autorizado, o modo explícito é:

```powershell
python manage.py seed_synthetic_data --reset-all --confirm-project-ref jgslsdtuzocjldwxnztw --settings=config.settings.local
```

O modo valida a referência confirmada, o host/usuário/nome do banco e o inventário de
tabelas antes de agir. O `flush` limpa as 32 tabelas públicas geridas pelo Django e as
repopula em uma transação; preserva a estrutura e `django_migrations`, e os sinais
`post_migrate` recriam os catálogos derivados de tipos de conteúdo e permissões. As 24
tabelas de negócio e as tabelas auxiliares operacionais recebem registros sintéticos;
os catálogos Django são reconstruídos pelo framework. O cenário contém 14 usuários
(coordenação, seis docentes e sete alunos), 42 matrículas, seis avaliações docentes
com seis participantes/respostas cada e seis notas agregadas da coordenação. Um sétimo
aluno permanece elegível para abrir um questionário e registrar uma nota, sem reduzir
nenhum agregado abaixo do limiar. Os avisos são endereçados aos sete alunos.
Se a conexão ou o inventário não corresponder ao esperado, o reset aborta.
O comando não envia emails nem altera schemas geridos pelo Supabase. `seed_auth` cria ou
atualiza contas de desenvolvimento, não faz reset completo e não substitui esse fluxo.
A suíte cria e remove banco temporário `test_` no servidor indicado por `DATABASE_URL`.

## Ambientes

- A conexão local aponta para o banco Supabase de testes sintéticos, não para produção.
  `migrate` pode alterar o schema: confirme `DATABASE_URL` e revise cada migration antes
  de executar; o seed não aplica migrations.
- Checks e suíte completa:
  `python manage.py check --settings=config.settings.local` e
  `python manage.py test --noinput --settings=config.settings.local`.
  Defina `EMAIL_BACKEND=django.core.mail.backends.locmem.EmailBackend` para impedir
  envio real de email durante os testes.
- Fotografia de 04/12/2026: `manage.py check` sem avisos e 57 testes aprovados,
  incluindo autenticação/aprovação, CRUD, modo demonstrativo, indicador geral e
  lembretes.
- O `build.sh` do Render executa checks e `collectstatic`, mas não aplica migrations.
- Startup no Render:
  `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --preload`.
- O `render.yaml` declara também o cron `trilha-lembretes`, executado diariamente às
  11h UTC (8h em São Paulo): `python manage.py send_trilha_reminders
  --settings=config.settings.production`. O cron usa as mesmas credenciais de banco,
  email e URL pública do web service; o comando respeita a configuração de cada escola
  e evita repetir o mesmo lembrete. Use `--school-id` para uma escola e `--dry-run`
  para simular.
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
O bloco menu + conteúdo é centralizado na viewport, com margens laterais iguais, e o
card de conta no topo da barra lateral é retangular (altura um pouco menor que a
largura), sem sombra verde e com os botões Perfil e Escola. O menu não repete os links
de perfil nem de dados da escola. Container até 1192 px, margens móveis de 20 px
(16 px até 420 px), corpo de 14–15 px. Listas longas usam rolagem interna; formulários
de adição e ações destrutivas abrem em diálogos (`modal.js`) centralizados. Todo campo
de senha recebe o botão de mostrar/ocultar por `password-toggle.js`. Foco visível com
`outline: 3px solid var(--mustard); outline-offset: 4px`.
Manter navegação por teclado, foco em menus/diálogos, skip link, suporte a
`prefers-reduced-motion`, alvos de toque legíveis, funções essenciais sem JavaScript
e critérios WCAG AA.

### Área interna por perfil

`templates/accounts/internal_base.html` é o shell comum (barra lateral, card de conta,
conteúdo e toasts); `_internal_nav.html` define o menu de cada perfil. As seções
seguem `docs/PLANO_ALTERACOES.md`:

| Perfil | Seções |
|---|---|
| Administrador | Painel, Escolas e Cadastros; modo demonstrativo disponível por escola |
| Coordenação | Painel, Usuários, Estrutura, Questionário, Ciclos, Lembretes, Resultados e relatórios, Moderação, Devolutivas e Avisos; Perfil e Escola ficam no card de conta |
| Professor | Painel e meus resultados, Devolutivas, Incluir aluno; Perfil no card de conta |
| Aluno | Avaliações disponíveis, Avaliar coordenação, Avisos; Perfil no card de conta |

As views da coordenação ficam em `accounts/coordinator_views.py` (Usuários,
Questionário, Ciclos e detalhe do ciclo, Resultados, Moderação); as rotas estão em
`accounts/urls.py` (`usuarios/`, `questionario/`, `ciclos/`, `resultados/`,
`moderacao/`). Acesso de outro perfil a uma seção restrita responde 404.

### Administração da plataforma

`accounts/admin_views.py` atende apenas superusuários ou contas com papel `admin`. O
Painel resume escolas ativas, pessoas, ciclos e cadastros pendentes. A tela de Escolas
é uma lista simples das escolas aprovadas com dois caminhos: `admin_school_detail`
(responsável, contas de coordenação, data de criação, estrutura, indicadores e
ativação/desativação/remoção com confirmação pelo nome) e `admin_school_demo` (contas de
coordenação, professores e alunos separadas por função; a lista geral de escolas mantém
apenas identificação e dados quantitativos da coordenação criadora).
A tela de Cadastros concentra a moderação: aprovação (com observação opcional), recusa
e reaprovação de um cadastro recusado.

O cadastro público cria a escola como `PENDING` e inativa, com a coordenação também
pendente e `email_verified=False`. Ao aprovar, a view ativa a escola e a coordenação
criadora, mas mantém a confirmação pendente; envia email assinado com validade de três
dias via `django.core.signing` (sem migration/tabela de token). O GET do link apenas
exibe a confirmação; o POST explícito marca `email_verified=True` sob lock, evitando
confirmação por scanners automáticos e invalidando o reuso pelo estado verificado.
Falha de entrega mantém o login bloqueado e pode ser corrigida pelo botão de reenvio no
detalhe da escola. O login informa que o email foi enviado. A recusa desativa a escola
e a coordenação, mantendo o histórico. Admins alteram o próprio email em rota separada
que exige senha atual; o formulário geral de perfil contém apenas nome e sobrenome.

O modo demonstrativo é uma ferramenta de apresentação: o administrador escolhe uma
conta e o sistema faz um `login()` real nela, sem pedir credenciais, liberando todas as
ações daquele perfil. A sessão guarda `trilha_demo_admin_id` e `trilha_demo_user_id`;
`_require_admin` reconhece o administrador original por essa chave, então as telas de
administração continuam acessíveis para trocar de conta. O banner fixo
(`templates/accounts/internal_base.html` + `static/js/demo-banner.js`) mede a própria
altura e alimenta `--demo-bar-h`, que desloca o layout sem cobrir o card de conta; ao
encerrar, `demo_exit_view` faz login de volta no administrador.

### Lembretes

A tela Lembretes da coordenação permite ativar/desativar o envio automático e definir
quantos dias antes do encerramento do ciclo o aviso deve sair. O comando
`send_trilha_reminders` cobre abertura/encerramento de avaliações, avaliação da
coordenação, devolutivas pendentes, moderação e avaliação da coordenação; cada evento
é registrado para não repetir o mesmo email. A prévia mostra o template HTML com a
identidade da TRILHA antes do envio.

### Avisos padronizados

Todo feedback de ação usa `django.contrib.messages` renderizado por
`templates/accounts/_toasts.html` (sucesso em verde, erro em vermelho, aviso em
mostarda) e animado por `static/js/toasts.js`. Login, logout, cadastro, criação de
turma/disciplina/vínculo, credencial provisória, avaliações, devolutivas e avisos
emitem mensagem, assim como aprovação/recusa de escolas, alterações de usuários,
perguntas, ciclos e configurações de lembrete; ao adicionar uma ação nova, inclua a
mensagem correspondente.

### Páginas de erro

`templates/403.html`, `404.html` e `500.html` estendem `accounts/error_base.html` e
usam `static/css/error.css`. `config/views.py` define `error_403`, `error_404`,
`error_500` e `csrf_failure`, registrados em `config/urls.py` (`handler403`,
`handler404`, `handler500`) e em `CSRF_FAILURE_VIEW`. Só aparecem com `DEBUG=False`;
para inspecionar localmente, use `manage.py runserver --insecure` com settings que
tenham `DEBUG=False`.
