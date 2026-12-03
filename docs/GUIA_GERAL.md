# Guia geral do agente — TRILHA

Este é o guia central do projeto: reúne os pontos essenciais de produto, banco, operação, segurança e interface. O [README](../README.md) apresenta o projeto e contém o início rápido local. Consulte o código e as migrations para confirmar o comportamento vigente; requisitos planejados não devem ser apresentados como funcionalidades prontas.

## Produto e estado

O TRILHA é uma plataforma web em desenvolvimento para apoiar a escuta pedagógica. Estudantes avaliam professores e a coordenação; professores e coordenação consultam informações agregadas adequadas a seus perfis. O ambiente público no Render é [trilhaatual.onrender.com](https://trilhaatual.onrender.com/); a área interna fica em [`/conta/painel/`](https://trilhaatual.onrender.com/conta/painel/) e requer conta ativa.

O código inclui autenticação e perfis, gestão escolar, convites, avaliações, resultados agregados, moderação, relatórios, devolutivas, avisos e notificações. Isso não significa que cada fluxo esteja validado em produção ou que o produto esteja pronto para adoção ampla. Permanecem pendentes a visão institucional completa da coordenação, a gestão administrativa completa de contas, a validação dos fluxos hospedados e o agendamento/validação dos lembretes. Gráficos avançados, rankings automáticos e previsões não são prioridade do escopo inicial.

## Perfis e regras essenciais

- **Aluno:** responde às avaliações disponíveis vinculadas às próprias matrículas, consulta indicadores gerais liberados, acompanha avisos destinados a si e edita somente os dados permitidos da própria conta. Não altera papel, matrícula ou turma.
- **Professor:** consulta somente resultados agregados próprios, acompanha devolutivas e pode incluir alunos apenas em turmas sob sua responsabilidade. Não vê respostas individuais, identidade de participantes, quem ainda não respondeu, nem resultados identificados de colegas; não altera papel, turmas, disciplinas ou permissões.
- **Coordenação:** administra a escola, organiza períodos e questionários, modera comentários, consulta indicadores institucionais e mantém comunicação com professores e alunos. Não associa respostas anônimas a alunos nem altera a própria função pela tela de perfil.

Cada perfil acessa somente dados e ações necessários à sua função. A avaliação docente usa formulário comum de cinco perguntas — clareza, organização, apoio à aprendizagem, comunicação e avaliação geral — em escala de 1 a 5, com opção “Não se aplica” e comentário opcional. Cada aluno responde uma vez por avaliação, vinculada à combinação de professor, disciplina, turma e período. Comentários são moderados para ocultar conteúdo identificador, ofensivo ou impróprio.

A avaliação da coordenação é uma nota de 1 a 5, sem texto, com nova participação permitida após 90 dias. Elegibilidade e nota são registros separados; a nota é agregada nos últimos 12 meses.

O limiar mínimo de divulgação é **cinco respostas**. Aplica-se a resultados, perguntas, comentários apresentados, filtros, comparações e exportações. Todo indicador deve informar período, contexto e quantidade; dados insuficientes devem ser ocultados e explicados. A média geral da escola usa a pergunta geral das avaliações docentes liberadas no período, não é nota oficial nem avaliação individual de professor. Comparações exigem perguntas, escalas e períodos equivalentes; não usar rankings como conclusão principal.

## Anonimato e dados

Nas avaliações de professores, `EvaluationParticipation` relaciona aluno e avaliação somente para controlar participação única. O conjunto de respostas relaciona-se à avaliação; cada resposta relaciona-se ao conjunto e à pergunta; comentários relacionam-se à avaliação e, se houver, ao moderador. Não há chave relacional entre participação e conteúdo nem campo de identidade do aluno nas tabelas de respostas/comentários. Na avaliação da coordenação, controle de elegibilidade e nota também são registros separados.

Por isso, o schema não permite identificar diretamente o autor por junção relacional. Isso não garante anonimato absoluto: contexto, respostas singulares, texto livre identificador ou registros externos podem permitir inferências. Comentários precisam de moderação e nunca se deve prometer anonimato absoluto.

O PostgreSQL é acessado pelo backend Django; a aplicação não expõe chave Supabase no frontend. A última verificação documentada, em 03/12/2026, registrou RLS desabilitado nas tabelas públicas. Antes de qualquer acesso direto do navegador ao Supabase, revisar RLS e políticas; mudanças de schema ou políticas devem ser versionadas em migrations Django.

## Código, banco e ambientes

- Stack principal: Python 3.12, Django 5.2, PostgreSQL, templates Django, HTML, CSS e JavaScript. A hospedagem usa Render, Gunicorn e WhiteNoise; emails transacionais usam a API do Brevo.
- O CSS usa Tailwind 4; fonte em `static/src/input.css` e arquivo distribuível em `static/css/app.css`.
- O workspace autorizado é `C:\dev\projects\Trilha`; quando necessário, o único repositório autorizado é `eduroqu3/TrilhaAtual`.
- Use somente o Supabase Trilha (`jgslsdtuzocjldwxnztw`) por PostgreSQL e `DATABASE_URL`. SQLite, outro projeto Supabase e PostgreSQL do Render não são alternativas. Nunca mostre ou registre URLs, tokens, senhas ou dados pessoais.
- Models e migrations Django são a fonte exclusiva do schema. Tabelas de negócio têm nomes físicos em português, agrupados pelos prefixos `escola_*`, `avaliacao_*` e `comunicacao_*`; as tabelas auxiliares do Django preservam nomes convencionais. A migration `accounts.0006_alter_announcement_classrooms_and_more` renomeia as tabelas sem apagar registros e foi aplicada ao Supabase Trilha em 03/12/2026.

Fotografia de metadados em 03/12/2026: 33 tabelas públicas, com 24 tabelas de negócio e 9 auxiliares do Django; contagens podem mudar com novas migrations. Nomes físicos de negócio:

- **Escola e acessos:** `escola_escolas`, `escola_usuarios`, `escola_turmas`, `escola_disciplinas`, `escola_matriculas`, `escola_vinculos_docencia`, `escola_convites`, `escola_registros_auditoria`.
- **Avaliações:** `avaliacao_periodos`, `avaliacao_perguntas`, `avaliacao_avaliacoes_docentes`, `avaliacao_participacoes`, `avaliacao_conjuntos_respostas`, `avaliacao_respostas`, `avaliacao_comentarios`, `avaliacao_controles_coordenacao`, `avaliacao_notas_coordenacao`.
- **Comunicação:** `comunicacao_devolutivas`, `comunicacao_mensagens_devolutiva`, `comunicacao_avisos`, `comunicacao_avisos_turmas`, `comunicacao_avisos_alunos`, `comunicacao_leituras_avisos`, `comunicacao_entregas_email`.
- **Apoio do Django:** `auth_group`, `auth_group_permissions`, `auth_permission`, `django_admin_log`, `django_content_type`, `django_migrations`, `django_session`, além de `escola_usuarios_groups` e `escola_usuarios_user_permissions`.

- O seed `accounts/management/commands/seed_synthetic_data.py` usa apenas dados sintéticos e recusa execução fora de banco cujo nome começa com `test_` e de uma transação de teste. Nunca executar seed ou testes com dados reais; a suíte cria e remove um banco temporário no servidor configurado.
- O seed cria seis alunos e seis professores, seis respostas e comentários por avaliação, registros de comunicação e apoio do Django; os testes confirmam que os agregados ultrapassam o limiar. Nunca use essas contas sintéticas fora do banco temporário.
- A conexão local aponta para o banco de produção. `migrate` altera o schema desse alvo; confirme `DATABASE_URL` e revise a migration antes de executar. Para testes, substitua o envio de email real por backend em memória/console.
- O `build.sh` do Render executa checks e `collectstatic`, mas não aplica migrations. Não presuma que o código local está publicado: após publicação autorizada, confira o deploy e os fluxos afetados.

O Render inicia o serviço com `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --preload`. As variáveis necessárias incluem `DJANGO_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `PUBLIC_BASE_URL`, `BREVO_API_KEY` e `DEFAULT_FROM_EMAIL`; use valores secretos do serviço, nunca os documente. Em produção, o backend de email é `accounts.email_backend.BrevoEmailBackend`. Se a URL usar o host direto `db.<ref>.supabase.co`, `config/settings/production.py` converte-o para o Session Pooler IPv4 oficial; não monte endpoints manualmente.

No ambiente Render, `DATABASE_CONN_MAX_AGE` é configurado como 300 segundos; o padrão local do código é 60. A conversão de pooler usa `aws-1-sa-east-1.pooler.supabase.com`, porta 5432 e usuário `postgres.<ref>`.

## Desenvolvimento, publicação e segurança

O início rápido local para Windows PowerShell está no [README](../README.md). Para validação, use `python manage.py check --settings=config.settings.local` e `python manage.py test accounts --noinput --settings=config.settings.local`, com `EMAIL_BACKEND=django.core.mail.backends.locmem.EmailBackend` para evitar envio real. Antes de `migrate`, confirme `DATABASE_URL`: testes criam e removem um banco temporário no servidor configurado, enquanto migrations alteram o schema do alvo.

Faça a menor alteração necessária, preserve mudanças preexistentes e use dados sintéticos. Confirme autenticação e escopo antes de consultar serviços externos. Commit, push, PR, deploy, alteração de variáveis e envio real de email requerem autorização explícita na solicitação atual; depois de publicar, valide o estado real do serviço. Não altere documentação sem solicitação explícita.

## Relatórios e comunicação

As exportações atuais são por avaliação: PDF para leitura resumida e CSV para análise tabular; ambas devem respeitar permissões e o limiar, sem identidades ou respostas individuais. Inclua somente comentários aprovados e sem dados pessoais. Devolutivas são conversas privadas entre coordenação e professor. Avisos podem ser destinados a todos os alunos, a turmas ou a alunos selecionados, e registram leitura.

Emails complementam as informações internas e não devem conter notas, comentários privados ou dados sensíveis. O comando `python manage.py send_trilha_reminders` cobre abertura/encerramento de avaliações, devolutivas pendentes, moderação e disponibilidade da avaliação da coordenação. `--dry-run` apenas contabiliza destinatários. Não há agendamento recorrente declarado no `render.yaml`; configurá-lo e validá-lo permanece pendente.

## Princípios de interface

Preserve a marca e os ativos existentes. A identidade usa tons de creme, verde profundo, verde escuro e mostarda, com Fraunces para títulos e Manrope para corpo, navegação e botões. A área interna deve priorizar produtividade e navegação clara, não elementos promocionais. Mantenha responsividade, navegação por teclado, foco visível, skip link, suporte a `prefers-reduced-motion` e critérios WCAG AA.

| Token | Cor | Uso |
|---|---|---|
| `--cream` | `#FAF6EE` | fundo e texto sobre verde |
| `--sand` | `#F0E9DA` | seções alternadas |
| `--deep` | `#216B58` | marca, destaque e ação primária |
| `--dark` | `#243A31` | texto principal |
| `--pale` | `#DCE8D4` | cartões e realces |
| `--sage` | `#9DBBA1` | elementos secundários |
| `--mustard` | `#E6A447` | foco e acento, não como fundo dominante |
| `--muted` | `#59685F` | texto de apoio |
| `--line` | `#D7D2C7` | divisórias |
| `--white` | `#FFFDF8` | superfícies elevadas |

Use layout em duas colunas no desktop e empilhado em mobile, sem rolagem horizontal. O foco deve ser visível (`outline: 3px solid var(--mustard); outline-offset: 4px`); preserve alvos de toque legíveis, rótulos acessíveis, foco em menus e diálogos, e funções essenciais sem JavaScript.

Em telas amplas, organize a área interna em três zonas persistentes: conta e ações pessoais, navegação lateral e área produtiva com contexto, ações e conteúdo. Em telas pequenas, torne a navegação recolhível e acessível, mantenha a conta disponível e dê à área produtiva toda a largura. Use container de até 1192 px no desktop, margens móveis de 20 px (16 px até 420 px), corpo de 14–15 px e line-height confortável.

## Referências

Consulte [`AGENTE.md`](AGENTE.md) para escopo, autorização e fluxo de trabalho; o [README](../README.md) contém a apresentação do projeto e o início rápido local.
