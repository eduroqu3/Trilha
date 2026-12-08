# Modelo de dados

O banco é um PostgreSQL hospedado no Supabase e acessado apenas pelo backend, pela variável `DATABASE_URL`. O schema público tem **34 tabelas**: 23 modelos da aplicação, 2 tabelas intermediárias de avisos, 2 tabelas de grupos e permissões do usuário e 7 tabelas internas do Django. Os nomes físicos são definidos em `Meta.db_table` e estão em português.

## 1. Inventário das tabelas

### 1.1 Escola e identidade (10 tabelas)

| Tabela | Modelo | Função |
| --- | --- | --- |
| `escola_escolas` | `School` | Escola como limite lógico de isolamento: aprovação, ativação, endereço e autoria do cadastro |
| `escola_usuarios` | `User` | Usuário por email, com papel, status, escola, confirmação de email e troca obrigatória de senha |
| `escola_usuarios_groups` | — | Associação de usuários a grupos do Django |
| `escola_usuarios_user_permissions` | — | Permissões individuais do Django |
| `escola_turmas` | `Classroom` | Turmas por escola e ano letivo |
| `escola_matriculas` | `Enrollment` | Relação aluno–turma, única por par |
| `escola_disciplinas` | `Subject` | Catálogo de disciplinas da escola |
| `escola_vinculos_docencia` | `TeachingAssignment` | Combinação professor–turma–disciplina; é a unidade avaliada |
| `escola_convites` | `Invitation` | Convites com token em hash, validade e turma opcional |
| `escola_registros_auditoria` | `AuditLog` | Ações administrativas, ator, objeto, resultado e horário |

### 1.2 Avaliação (10 tabelas)

| Tabela | Modelo | Função |
| --- | --- | --- |
| `avaliacao_periodos` | `EvaluationPeriod` | Ciclo com datas, publicação, instruções e público |
| `avaliacao_ciclo_perguntas` | `EvaluationPeriodQuestion` | Seleção ordenada e congelada de perguntas por ciclo |
| `avaliacao_perguntas` | `EvaluationQuestion` | Catálogo de perguntas, posição e marcação de pergunta geral |
| `avaliacao_avaliacoes_docentes` | `TeacherEvaluation` | Interseção entre ciclo e vínculo docente avaliado |
| `avaliacao_participacoes` | `EvaluationParticipation` | Registro identificável de que um aluno participou; impede duplicidade |
| `avaliacao_conjuntos_respostas` | `AnonymousAnswerSheet` | Conjunto anônimo de respostas de uma avaliação docente |
| `avaliacao_respostas` | `AnonymousAnswer` | Nota por pergunta dentro do conjunto anônimo |
| `avaliacao_comentarios` | `AnonymousComment` | Texto anônimo, status de moderação e moderador |
| `avaliacao_controles_coordenacao` | `CoordinatorEvaluationControl` | Janela de 90 dias para o aluno avaliar a coordenação novamente |
| `avaliacao_notas_coordenacao` | `CoordinatorRating` | Nota mensal da coordenação, sem aluno nem horário individual |

### 1.3 Comunicação (7 tabelas)

| Tabela | Modelo | Função |
| --- | --- | --- |
| `comunicacao_avisos` | `Announcement` | Avisos publicados por uma escola |
| `comunicacao_avisos_turmas` | — | Destinatários de um aviso por turma |
| `comunicacao_avisos_alunos` | — | Destinatários de um aviso por aluno |
| `comunicacao_leituras_avisos` | `AnnouncementRead` | Leitura por aluno, idempotente |
| `comunicacao_devolutivas` | `FeedbackThread` | Conversa privada entre coordenação e professor |
| `comunicacao_mensagens_devolutiva` | `FeedbackMessage` | Mensagens e autoria dentro da conversa |
| `comunicacao_entregas_email` | `EmailDelivery` | Idempotência e resultado das notificações por email |

### 1.4 Tabelas internas do Django (7 tabelas)

`django_migrations`, `django_content_type`, `auth_permission`, `auth_group`, `auth_group_permissions`, `django_admin_log` e `django_session`.

## 2. Relacionamentos principais

### 2.1 Núcleo escolar

```text
School
├── User                         escola_usuarios.school_id
├── Classroom                    escola_turmas.school_id
├── Subject                      escola_disciplinas.school_id
├── EvaluationPeriod             avaliacao_periodos.school_id
├── Announcement                 comunicacao_avisos.school_id
├── FeedbackThread               comunicacao_devolutivas.school_id
└── CoordinatorRating            avaliacao_notas_coordenacao.school_id
```

`User` tem um papel (`admin`, `coordinator`, `teacher` ou `student`) e, normalmente, pertence a uma `School`. A escola é o limite lógico de isolamento: as views filtram objetos pela escola do usuário e pelas responsabilidades do papel.

`Enrollment` liga estudantes a turmas com unicidade por `(student, classroom)`. `TeachingAssignment` liga professor, turma e disciplina com unicidade por `(teacher, classroom, subject)`. A avaliação aponta para esse vínculo, e não apenas para uma pessoa.

### 2.2 Configuração de um ciclo

```text
School
  └── EvaluationPeriod (ciclo)
       ├── EvaluationPeriodQuestion ──> EvaluationQuestion
       └── TeacherEvaluation
             └── TeachingAssignment
                   ├── User (teacher)
                   ├── Classroom
                   └── Subject
```

`EvaluationPeriodQuestion` preserva a posição e o conjunto de perguntas do ciclo, evitando que uma alteração posterior no catálogo reescreva o histórico. `TeacherEvaluation` tem restrição única `(teaching_assignment, period)`.

### 2.3 Participação e respostas

```text
User (student) ──> EvaluationParticipation ──> TeacherEvaluation
                                                    │
                                                    ├── AnonymousAnswerSheet
                                                    │     └── AnonymousAnswer ──> EvaluationQuestion
                                                    │
                                                    └── AnonymousComment
```

`EvaluationParticipation` guarda `student_id` e `evaluation_id`, com unicidade por par, para impedir resposta duplicada. `AnonymousAnswerSheet` guarda apenas a avaliação; `AnonymousAnswer` guarda conjunto, pergunta e nota; `AnonymousComment` guarda avaliação, texto e estado de moderação. Nenhum desses três registros tem coluna de aluno, participação, email ou horário de envio.

### 2.4 Comunicação

Avisos pertencem a uma escola e a um autor. O público pode ser todos os alunos, turmas selecionadas ou alunos selecionados; as tabelas intermediárias materializam os destinatários. `AnnouncementRead` torna a leitura idempotente por `(announcement, student)`.

Devolutivas são conversas privadas entre coordenação e professor e registram autoria das mensagens — elas não são anônimas, porque existem para o diálogo.

`EmailDelivery` pertence ao destinatário e usa a chave lógica `(user, kind, target_type, target_id)` para impedir envio duplicado.

## 3. Anonimato no modelo

| Elemento | Guarda identidade? | Observação |
| --- | --- | --- |
| `EvaluationParticipation` | Sim | Necessário para elegibilidade e resposta única |
| `AnonymousAnswerSheet` | Não | Apenas a avaliação docente |
| `AnonymousAnswer` | Não | Conjunto, pergunta e nota |
| `AnonymousComment` | Não | Avaliação, texto e moderação |
| `CoordinatorRating` | Não | Escola, mês e nota |
| `CoordinatorEvaluationControl` | Sim | Apenas a janela de elegibilidade, sem a nota enviada |

O limiar de cinco respostas (`MINIMUM_DISCLOSURE_COUNT` em `accounts/evaluation_metrics.py`) é aplicado na camada de métricas para médias, distribuições, filtros, comparações, comentários e exportações. Abaixo dele, a interface mostra a explicação de proteção em vez do dado.

## 4. Migrações

O banco tem as **13 migrações** da aplicação aplicadas (`accounts.0001` a `accounts.0013`) e nenhuma pendente.

| Migração | Conteúdo |
| --- | --- |
| `0001_initial` | Cria `School`, `User`, `Invitation` e `AuditLog` |
| `0002_school_created_by_school_deleted_at_and_more` | Autoria, exclusão lógica e relações da escola |
| `0003_user_must_change_password_classroom_and_more` | Troca obrigatória de senha, turmas, disciplinas, matrículas e vínculos |
| `0004_evaluationquestion_evaluationperiod_and_more` | Ciclos, perguntas, avaliações, participações, respostas anônimas e notas da coordenação |
| `0005_announcement_feedbackthread_feedbackmessage_and_more` | Avisos, leituras, devolutivas, mensagens e entregas de email |
| `0006_alter_announcement_classrooms_and_more` | Padroniza os nomes físicos das tabelas em português |
| `0007_alter_evaluationperiod_options_and_more` | Aprovação de escolas e ajustes de opções dos ciclos |
| `0008_emaildelivery_error_message_and_more` | Estado de erro nas entregas, instruções do questionário e seleção de perguntas por ciclo |
| `0009_copy_active_catalog_to_periods` | Copia o catálogo ativo para os ciclos existentes, preservando histórico |
| `0010_alter_emaildelivery_status` | Inclui o estado `pending` nas entregas |
| `0011_enable_row_level_security` | Habilita RLS nas tabelas públicas existentes |
| `0012_results_query_indexes` | Índices para o painel de resultados |
| `0013_school_address_and_query_indexes` | Endereço da escola, índices de consulta e remoção de campos legados do cadastro da escola |

Para evoluir o schema: altere `accounts/models.py`, gere a migração com `python manage.py makemigrations accounts`, revise o arquivo gerado e aplique com `python manage.py migrate`. O banco não deve ser alterado manualmente sem migração correspondente.

## 5. Row Level Security

O comando `python manage.py check_rls` lista as tabelas públicas, conta quantas têm RLS e quantas políticas existem, e falha se alguma tabela ficar sem RLS. Com `--probe`, ele ainda tenta ler `escola_escolas` com o papel `anon` e confirma que o acesso é negado. Hoje as 34 tabelas do schema público têm RLS habilitado e **nenhuma política** cadastrada para os papéis `anon` e `authenticated`.

Esse é o comportamento esperado da estratégia adotada: o navegador nunca acessa o Supabase diretamente, então o bloqueio por RLS sem políticas impede qualquer leitura pública, e a autorização granular fica no backend Django, que usa a conexão do servidor.

A decisão tem uma consequência prática: qualquer mudança que passe a expor o banco a um cliente público (aplicativo móvel, API externa, outro papel de banco) exige criar políticas RLS específicas antes de liberar o acesso.

## 6. Dados sintéticos

O comando `seed_synthetic_data` cria escolas, pessoas, turmas, ciclos, respostas, comentários e avisos fictícios para demonstração. As condições de execução e o efeito sobre o banco estão em [Operação](operacao.md#seed-de-demonstração).
