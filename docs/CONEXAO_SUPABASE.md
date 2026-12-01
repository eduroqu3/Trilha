# Conexão do TRILHA ao Supabase

## Projeto selecionado

A conexão solicitada aponta ao projeto Supabase **Trilha**:

- Project ref: `jgslsdtuzocjldwxnztw`
- Região: `sa-east-1`
- API URL: `https://jgslsdtuzocjldwxnztw.supabase.co`
- Host PostgreSQL direto: `db.jgslsdtuzocjldwxnztw.supabase.co:5432`
- Banco padrão: `postgres`; engine PostgreSQL 17.12
- Estado observado em 01/12/2026: `ACTIVE_HEALTHY`; schema `public` sem tabelas e sem migrations registradas.

Somente este projeto está no escopo desta conexão. Não consultar, usar ou alterar qualquer outro projeto Supabase sem autorização explícita do usuário. Testes de integração devem usar um ambiente isolado e aprovado.

## Como a aplicação se conecta

O fluxo de runtime é **Django → PostgreSQL do Supabase**. A aplicação usa a ORM do Django e a variável `DATABASE_URL`; não usa uma chave da API Supabase como senha do PostgreSQL e não acessa o banco pelo navegador.

`config/settings.py` carrega o `.env` local com `python-dotenv`. Se `DATABASE_URL` estiver definido, `dj-database-url` interpreta a URL, o driver `psycopg` conecta ao PostgreSQL e o SSL é exigido. O tempo de reutilização das conexões é configurável por `DATABASE_CONN_MAX_AGE` (padrão: 60 segundos). Sem URL, permanece o backend `dummy` apenas para que a landing estática atual continue funcionando; esse modo não permite persistir dados nem executar funcionalidades internas.

O arquivo `.env.example` contém apenas um modelo de URL, sem senha real. Copie-o para `.env` e substitua o placeholder pela string de conexão obtida em **Supabase Dashboard → projeto Trilha → Connect**. `.env` já é ignorado pelo Git. Nunca coloque a URL preenchida em commits, tickets ou código de frontend.

A URL direta do exemplo funciona quando o ambiente cliente alcança o endpoint IPv6 (ou se o projeto tiver conectividade IPv4 habilitada). Se a máquina/rede for apenas IPv4, copie do painel **Connect** a URL do pooler em modo **Session**. Para o servidor Django persistente, use conexão direta ou session pooler; o pooler **Transaction** é voltado a conexões curtas/serverless. Use SSL. Senhas com caracteres reservados precisam estar codificadas para URL.

## Verificação da conexão

`manage.py check` valida a configuração Django, mas não prova que o banco aceitou a senha. Depois de preencher `.env`, esta chamada abre uma conexão real, sem gravar dados:

```powershell
.\.venv\Scripts\python.exe manage.py shell -c "from django.db import connection; connection.ensure_connection(); print('Conectado:', connection.vendor)"
```

Na verificação inicial, a consulta de leitura do conector confirmou comunicação com o PostgreSQL 17.12 do projeto `Trilha`. A conexão **do processo Django local** ainda depende de `DATABASE_URL` com a senha do banco; essa senha não é fornecida pelo conector Supabase e não está no repositório.

## Schema, migrations e testes

- Modelos novos ou alterados devem gerar migrations Django (`python manage.py makemigrations`); revisar e versionar os arquivos de migration junto com o código.
- Aplicar migrations só no ambiente de desenvolvimento escolhido (`python manage.py migrate`) e verificar os resultados pela aplicação.
- Migrations Django versionadas são a fonte de verdade do schema. Operações DDL manuais pelo MCP (`apply_migration`) exigem atualizar/sincronizar a história de migrations do Django para evitar drift.
- Executar testes de integração em uma base isolada, com dados sintéticos. Não usar uma base com dados reais de estudantes para testes; não copiar dados de produção para desenvolvimento.
- Antes de aplicar mudanças em ambiente de produção, revisar o plano, impacto, backup e possibilidade de reversão.

## Como o assistente acessa o Supabase

O assistente usa o conector **Supabase MCP** autorizado nesta sessão, separado das credenciais de runtime da aplicação. Esse conector permitiu localizar o projeto e executar uma consulta de leitura para confirmar o serviço. As ferramentas disponíveis incluem listar projetos/organizações, consultar status e metadados, listar tabelas e migrations, executar SQL e aplicar migrations. Também há operações de projeto/branch, como criar projeto (escolhendo a organização e confirmando qualquer custo), pausar/restaurar projeto e gerenciar branches.

- Consultas de leitura devem selecionar somente as colunas necessárias e incluir `LIMIT`; resultados grandes devem ser paginados.
- `execute_sql` é para consultas e operações DML pontuais; DDL deve usar `apply_migration` e ainda ser refletido em migrations Django.
- O token de autorização do conector é gerenciado pela sessão e não é salvo neste repositório nem repassado à aplicação.
- O conector não revelou a senha do banco. Para a aplicação Django conectar diretamente, o proprietário do projeto precisa preencher `DATABASE_URL` em `.env` ou no cofre de segredos da implantação.
- Acesso para criar/provisionar projetos depende das organizações e permissões conectadas; criação com custo requer seleção de organização e confirmação do valor. O conector não equivale a acesso irrestrito à conta, faturamento ou gestão de credenciais pessoais.

Documentação oficial: [conectar aplicações ao PostgreSQL Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres) e [conectar com SSL](https://supabase.com/docs/guides/database/psql).
