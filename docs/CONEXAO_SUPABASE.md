# Supabase e banco de dados Django

## Projeto e limites

A aplicação TRILHA usa o projeto Supabase **Trilha**: ref `jgslsdtuzocjldwxnztw`, região `sa-east-1`, API `https://jgslsdtuzocjldwxnztw.supabase.co` e PostgreSQL direto em `db.jgslsdtuzocjldwxnztw.supabase.co:5432`.

Use somente esse projeto; nunca consulte ou altere `trilha-dev` nem qualquer outro projeto sem autorização explícita. Estado registrado em 01/12/2026: PostgreSQL 17.12 ativo, sem tabelas ou migrations. É apenas um retrato daquela data; confira o estado atual antes de depender dele.

## Conexão da aplicação

O fluxo é **Django → PostgreSQL**, por `DATABASE_URL`; a aplicação não usa chave Supabase no frontend. `config/settings.py` carrega `.env` com `python-dotenv`, interpreta a URL com `dj-database-url`, usa `psycopg` com SSL e configura `DATABASE_CONN_MAX_AGE` (padrão: 60 s). Sem URL, o backend `dummy` permite apenas servir a landing; não oferece persistência nem funcionalidades internas.

Copie `.env.example` para `.env` e substitua o placeholder pela URL obtida em **Supabase Dashboard → Trilha → Connect**. `.env` é ignorado pelo Git. Nunca revele, imprima, registre em logs, versione ou envie a URL preenchida ou outros segredos. Em produção, use o cofre de segredos da plataforma.

A conexão direta requer acesso IPv6. Em rede somente IPv4, use a URL do pooler em modo **Session**; para servidor Django persistente, evite o modo **Transaction**. Exija SSL e codifique caracteres reservados da senha para URL.

## Acesso do assistente e verificações

O conector Supabase MCP do assistente é separado da `DATABASE_URL` do Django. Ele não revela a senha do banco; permissões disponíveis dependem da conexão autorizada. Consultas devem ler apenas as colunas necessárias, incluir `LIMIT` e paginar resultados extensos. Prefira leitura para diagnóstico.

`manage.py check` valida a configuração Django, não a conexão ao banco. Para testar a conexão real, sem escrita, com `.env` já configurado:

```powershell
.\.venv\Scripts\python.exe manage.py shell -c "from django.db import connection; connection.ensure_connection(); print('Conectado:', connection.vendor)"
```

A última verificação registrada via conector confirmou PostgreSQL 17.12; isso não substitui um teste do processo Django local.

## Schema, testes e operações

- Models e migrations Django versionadas são a fonte de verdade do schema. Revise e versione migrations geradas por `makemigrations`.
- Aplique migrations (`migrate`) somente no ambiente autorizado para a tarefa. DDL via Supabase MCP precisa ser refletido na história de migrations Django para evitar divergência.
- Testes de integração usam banco isolado e dados sintéticos; nunca copie dados reais de estudantes para desenvolvimento.
- Antes de uma mudança em produção, exija autorização explícita e revise impacto, backup e reversão.

Referências: [conectar ao PostgreSQL](https://supabase.com/docs/guides/database/connecting-to-postgres) · [SSL](https://supabase.com/docs/guides/database/psql)
