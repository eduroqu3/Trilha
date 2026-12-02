# Supabase e banco de dados Django

## Projeto autorizado

O TRILHA usa somente o projeto Supabase **Trilha**, ref `jgslsdtuzocjldwxnztw`. Não consultar ou alterar `trilha-dev` nem qualquer outro projeto sem autorização explícita. O banco da aplicação é PostgreSQL Supabase, não SQLite nem PostgreSQL do Render.

## Fluxo e segredo

```text
Django → DATABASE_URL → PostgreSQL Supabase Trilha
```

Localmente, `python-dotenv` carrega `.env` criado a partir de `.env.local.example`; no Render, use `.env.render.example` como referência e mantenha os valores reais no cofre de variáveis. `dj-database-url` interpreta a URL, `psycopg` fornece o driver e `DATABASE_CONN_MAX_AGE` controla a reutilização das conexões. O frontend não usa chave Supabase.

Copie `.env.local.example` para `.env` e preencha a URL obtida no painel **Supabase → Trilha → Connect**, com SSL. Nunca revele, imprima, registre, versione ou envie a URL preenchida, senha ou qualquer segredo. O ambiente local rejeita a execução sem `DATABASE_URL`; SQLite não deve ser usado em desenvolvimento, checks ou testes.

Para o Render, a configuração de produção converte automaticamente um host direto `db.<ref>.supabase.co` no Session Pooler IPv4 oficial, evitando dependência de rota IPv6. Não monte endpoints manualmente nem altere a URL sem revisar a conexão oficial do projeto.

## Schema e operações

Models e migrations Django versionadas são a fonte de verdade. Qualquer DDL aplicada por ferramenta externa deve ser refletida em migration. Testes usam banco de teste PostgreSQL derivado de `DATABASE_URL` e dados sintéticos; nunca copiar dados reais.

Não executar `migrate`, DDL, DML ou alterações de produção sem autorização explícita e revisão de impacto, backup e reversão. Uploads persistentes não devem usar o filesystem efêmero do Render.

## Segurança do banco

Na última verificação somente leitura, o Supabase informou RLS desabilitado nas tabelas públicas Django. Isso é um risco crítico caso uma chave pública do Supabase seja exposta: as tabelas podem ficar acessíveis aos papéis `anon` e `authenticated`. O backend atual usa `DATABASE_URL` e não expõe chave Supabase no frontend, mas a correção definitiva exige definir políticas compatíveis com o Django antes de habilitar RLS. Não aplicar o SQL de habilitação automaticamente nem sem autorização explícita, pois habilitar RLS sem políticas pode bloquear o acesso da aplicação.

## Verificações sem escrita

```powershell
python manage.py check --settings=config.settings.local
python manage.py shell --settings=config.settings.local -c "from django.db import connection; connection.ensure_connection(); print('POSTGRES_CONNECTION_OK', connection.vendor)"
python manage.py test accounts --noinput --settings=config.settings.local
```

`manage.py check` valida a configuração; `ensure_connection()` confirma acesso real ao PostgreSQL. Antes de deploy, o build roda `python manage.py check --deploy`. Consultas via conector Supabase devem ler apenas as colunas necessárias, usar `LIMIT` explícito e paginar leituras extensas.
