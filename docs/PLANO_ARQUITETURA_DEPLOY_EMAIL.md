# Plano de arquitetura, deploy e email

## Decisão principal

A aplicação será um monólito Django modular, hospedado inicialmente no Render, conectado ao PostgreSQL do projeto Supabase **Trilha** por `DATABASE_URL`. Os emails transacionais usarão a API HTTPS do Resend. Essa combinação mantém o backend tradicional, evita SMTP bloqueado no plano gratuito do Render e permite migrar para planos pagos sem reescrever a aplicação.

O plano gratuito do Render serve para protótipo, homologação e demonstração: o serviço pode desligar após inatividade, o filesystem é efêmero e há limites de uso. A operação real de escolas deverá ser reavaliada antes da publicação, com backups e plano pago quando necessário.

## Estrutura final prevista

```text
Trilha/
├── manage.py
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── build.sh
├── render.yaml                 # opcional
├── config/
│   ├── settings/               # base, local e production
│   ├── urls.py
│   ├── wsgi.py
│   ├── asgi.py
│   └── email_backend.py
├── core/                       # permissões, validadores e utilitários comuns
├── accounts/                   # usuários, convites e autenticação
├── schools/                    # escolas e vínculos institucionais
├── academic/                   # anos, turmas, disciplinas e matrículas
├── surveys/                    # questionários, versões e ciclos
├── responses/                  # participação, respostas e anonimização
├── reporting/                  # agregações, resultados e devolutivas
├── notifications/              # eventos e templates de email
├── audit/                      # auditoria restrita
├── templates/
├── static/
├── scripts/
├── docs/
└── .github/workflows/          # testes e CI
```

A divisão será feita gradualmente. Não serão introduzidos microsserviços, API REST, Celery, Redis ou Channels sem necessidade comprovada.

## Banco de dados principal

Models e migrations Django são a fonte de verdade do schema. O banco de produção é PostgreSQL no Supabase Trilha; o frontend não acessa o banco nem usa chave Supabase.

### Identidade e instituição

- `schools_school`: nome, slug, estado, criador, exclusão lógica e datas.
- `accounts_user`: email, senha hash, nome, estado, verificação e dados básicos.
- `school_memberships`: usuário, escola, papel, estado e período do vínculo. Substituirá gradualmente o vínculo único direto em `User`.
- `invitations`: email, escola, papel, hash do token, validade, aceite, revogação e tentativas de envio.
- `audit_logs`: ator, ação, objeto, resultado, data e contexto mínimo. Nunca guardar senhas, tokens, respostas ou texto aberto.

Papéis previstos: coordenação, professor e aluno. O servidor sempre valida escola, papel, sessão, dados e CSRF.

### Estrutura acadêmica

- `academic_years`: ano/período da escola.
- `classes`: turmas vinculadas ao ano.
- `subjects`: disciplinas da escola.
- `class_memberships`: alunos matriculados, estado e período.
- `teacher_assignments`: professor, turma, disciplina e período.

A importação CSV deverá apresentar prévia, duplicidades e erros por linha antes de gravar.

### Questionários e ciclos

- `questionnaires`: título, descrição, escola, estado e criador.
- `questionnaire_versions`: versão imutável publicada de um questionário.
- `questions`: tipo, enunciado, posição, obrigatoriedade e anonimato.
- `question_options`: alternativas ordenadas.
- `survey_cycles`: aplicação da versão, período, estado e limiar mínimo de agregação.
- `cycle_targets`: turmas, disciplinas e professores autorizados.
- `cycle_participants`: autorização e situação de participação, separada do conteúdo.

Estados típicos: `draft`, `scheduled`, `open`, `closed`, `published` e `cancelled`.

### Respostas e publicação

- `response_submissions`: envio anônimo, ciclo, versão, estado e data.
- `participation_records`: relação restrita entre participação e envio, sem expor identidade na área de resultados.
- `answers`: resposta textual ou numérica por pergunta.
- `answer_options`: alternativas escolhidas.
- `result_publications`: escopo, limiar aplicado, publicador e data.
- `aggregated_results`: snapshots de médias, distribuições e percentuais publicados.
- `open_response_moderations`: moderação, ocultação ou redação de respostas abertas.
- `feedback_publications`: devolutivas pedagógicas para público autorizado.

Resultados publicados devem ser snapshots e só podem ser gerados quando o grupo atingir o limiar mínimo configurado pela escola. O anonimato reduz associação direta, mas não elimina inferências por contexto.

### Notificações

`email_events` registrará somente tipo de evento, provedor, ID da mensagem, estado, erro técnico e datas. Eventos previstos: convite, redefinição de senha, ativação, abertura de ciclo, prazo, resultado e devolutiva.

## Componentes e responsabilidades

- **Django:** ORM, migrations, autenticação, sessões, CSRF, templates, formulários, administração e integração de email.
- **Gunicorn:** servidor WSGI de produção para `config.wsgi:application`. `runserver` fica somente no desenvolvimento.
- **WhiteNoise:** serve arquivos estáticos coletados pelo `collectstatic`, com compressão e nomes versionados. Não deve armazenar uploads de usuários.
- **psycopg:** driver PostgreSQL.
- **dj-database-url:** interpreta `DATABASE_URL`.
- **python-dotenv:** carrega `.env` somente localmente.
- **Tailwind CSS:** compila CSS antes do deploy; não executa por requisição.
- **Resend:** entrega de email transacional por API HTTPS.

Celery/Redis só serão adicionados se o volume exigir fila, retry e processamento assíncrono. Django REST Framework só será adicionado se surgir uma API real. Channels só será necessário para WebSockets.

## Hospedagem e deploy

Arquitetura:

```text
Navegador --HTTPS--> Render Web Service --Gunicorn--> Django
                                      ├── WhiteNoise
                                      ├── Resend API (HTTPS)
                                      └── Supabase PostgreSQL (DATABASE_URL)
```

### Comandos previstos

Build command:

```bash
pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate --noinput
```

A migration deve ser executada somente após revisão e autorização da alteração. Quando disponível no plano adotado, preferir o pre-deploy do Render para migrations.

Start command:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
```

Dependências adicionais previstas, com versões fixadas antes da implementação:

```text
gunicorn
whitenoise
resend
```

O CSS compilado continuará versionado inicialmente. O pipeline futuro poderá executar testes, compilar Tailwind e verificar migrations antes do deploy.

### Variáveis de ambiente

Local:

```env
DEBUG=True
DJANGO_SECRET_KEY=chave-local
ALLOWED_HOSTS=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000
DATABASE_URL=
DATABASE_CONN_MAX_AGE=60
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=TRILHA <no-reply@localhost>
PUBLIC_BASE_URL=http://127.0.0.1:8000
```

Produção no Render:

```env
DEBUG=False
DJANGO_SECRET_KEY=valor-aleatorio-gerado
ALLOWED_HOSTS=servico.onrender.com,app.exemplo.org
CSRF_TRUSTED_ORIGINS=https://servico.onrender.com,https://app.exemplo.org
DATABASE_URL=URL_DO_CONNECT_DO_SUPABASE
DATABASE_CONN_MAX_AGE=60
EMAIL_BACKEND=config.email_backend.ResendEmailBackend
RESEND_API_KEY=re_...
DEFAULT_FROM_EMAIL=TRILHA <notificacoes@dominio-verificado.org>
PUBLIC_BASE_URL=https://app.exemplo.org
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

Valores reais ficam no cofre de segredos da hospedagem. Nunca versionar `.env`, URL preenchida, senha, API key ou token. Antes de produção, executar `python manage.py check --deploy`.

## Email transacional

O código atual já usa `send_mail()` para convites e as views padrão do Django para redefinição. Porém, o backend atual é `console.EmailBackend`: ele imprime a mensagem no terminal e não envia email real. Também falta remetente de domínio verificável e configuração de provedor.

A solução mais simples será um backend Django que envie pela API HTTPS do SDK Python do Resend. SMTP não é a escolha para o Render gratuito, pois as portas SMTP tradicionais são bloqueadas nesse plano. O Resend oferece plano gratuito com limite de volume; esse limite deve ser conferido no momento da implantação.

Fluxo:

```text
Django send_mail()
  → backend Resend
  → RESEND_API_KEY via HTTPS
  → Resend
  → destinatário
```

Pré-requisitos:

1. Possuir domínio ou subdomínio controlado pela equipe.
2. Verificar DNS no Resend com DKIM, SPF e DMARC.
3. Usar `from` pertencente ao domínio verificado.
4. Armazenar `RESEND_API_KEY` somente no Render.
5. Registrar apenas ID e estado técnico do provedor.
6. Testar inbox, spam, bounce e redefinição com endereços controlados.

Templates devem existir em versões texto e HTML para convite, redefinição, ativação, ciclos, resultados e devolutivas. Emails nunca devem conter respostas, segredos ou dados desnecessários.

O envio síncrono é suficiente para a primeira versão. Fila assíncrona será avaliada somente quando houver envio em lote ou necessidade real de retry.

## Ordem de implementação

1. Produção: settings separados, Gunicorn, WhiteNoise, HTTPS, hosts e `check --deploy`.
2. Email: backend Resend, domínio, templates, logs mínimos e testes reais controlados.
3. Instituição: memberships, turmas, disciplinas, matrículas e importação CSV.
4. Questionários: versões, perguntas, ciclos e participantes.
5. Respostas: separação de participação, anonimização, moderação e agregação.
6. Operação: backups, observabilidade, CI, homologação e plano de reversão.

## Referências técnicas

- [Render: deploy Django](https://render.com/docs/deploy-django)
- [Render: plano gratuito](https://render.com/docs/free)
- [Render: deploys](https://render.com/docs/deploys)
- [Django: checklist de produção](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)
- [Gunicorn: execução](https://docs.gunicorn.org/en/stable/run.html)
- [WhiteNoise com Django](https://whitenoise.readthedocs.io/en/stable/django.html)
- [Resend: Python](https://resend.com/docs/send-with-python)
- [Supabase: conexão PostgreSQL](https://supabase.com/docs/guides/database/connecting-to-postgres)
