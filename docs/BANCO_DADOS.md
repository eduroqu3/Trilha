# Banco de dados

## Tecnologia e escopo autorizado

Todos os ambientes, checks e testes usam PostgreSQL por `DATABASE_URL`; SQLite é proibido. A configuração base falha se a variável estiver ausente. O único projeto autorizado é o Supabase **Trilha**, ref `jgslsdtuzocjldwxnztw`; não use outros projetos nem PostgreSQL do Render.

Models e migrations Django versionadas são a fonte de verdade do schema. DDL feita externamente precisa ser refletida em migration.

## Operações e dados de teste

Não execute `migrate`, DDL, DML ou alteração de produção sem autorização explícita e revisão de impacto, backup e reversão. Testes devem usar banco PostgreSQL derivado da configuração e dados sintéticos; nunca copie dados reais.

A suíte Django pode criar um banco/schema de teste. Antes de executá-la, confirme que `DATABASE_URL` aponta para o alvo autorizado e seguro; não rode testes que possam escrever em produção sem autorização explícita.

## RLS

A última situação documentada para as tabelas públicas Django é RLS desabilitado. Isso é um risco se uma chave pública do Supabase for exposta; a aplicação atual acessa o PostgreSQL pelo backend Django e não expõe uma chave Supabase no frontend. Não habilite RLS sem políticas compatíveis com o acesso Django e autorização explícita: habilitar sem políticas pode bloquear a aplicação. Confirme o estado atual por leitura autorizada antes de qualquer ação.

## Diagnóstico e comandos

Consultas diagnósticas devem ser somente leitura, selecionar apenas as colunas necessárias, incluir `LIMIT` explícito e paginar leituras extensas.

Checks de configuração e conexão:

```powershell
python manage.py check --settings=config.settings.local
python manage.py shell --settings=config.settings.local -c "from django.db import connection; connection.ensure_connection(); print(connection.vendor)"
```

A conexão é confirmada por `ensure_connection()`. A suíte usa apenas dados sintéticos e pode criar banco/schema de teste, conforme a seção anterior:

```powershell
python manage.py test accounts --noinput --settings=config.settings.local
```

O build executa `python manage.py check --deploy`; migrations permanecem fora do build.
