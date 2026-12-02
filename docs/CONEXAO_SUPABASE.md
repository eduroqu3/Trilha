# Supabase e banco de dados Django

## Projeto e limites

A aplicação TRILHA usa somente o projeto Supabase **Trilha**, ref `jgslsdtuzocjldwxnztw`. Nunca consulte ou altere `trilha-dev` nem qualquer outro projeto sem autorização explícita.

O estado registrado anteriormente do banco é apenas um retrato. Confira o estado atual antes de depender dele. O banco de produção deve ser PostgreSQL no Supabase, não SQLite nem o PostgreSQL gratuito do Render.

## Conexão da aplicação

O fluxo é:

```text
Django → PostgreSQL Supabase
```

A aplicação usa `DATABASE_URL`, carregada localmente por `python-dotenv` e fornecida em produção pelo cofre de segredos do Render. `dj-database-url` interpreta a URL, `psycopg` fornece o driver e `DATABASE_CONN_MAX_AGE` controla a reutilização das conexões.

A aplicação não usa chave Supabase no frontend. Sem `DATABASE_URL`, o fallback SQLite serve apenas ao desenvolvimento local e não oferece persistência de produção.

Copie `.env.example` para `.env` e substitua o placeholder pela URL obtida em **Supabase Dashboard → Trilha → Connect**. `.env` é ignorado pelo Git. Nunca revele, imprima, registre em logs, versione ou envie a URL preenchida, senha ou qualquer segredo.

## Escolha da conexão

- Backend persistente com IPv6: conexão direta do painel **Connect**.
- Rede IPv4-only: pooler compartilhado em modo **Session**.
- Funções serverless: pooler compartilhado em modo **Transaction**, com as limitações próprias desse modo.

O Render será usado como backend web tradicional com Gunicorn. A URL final deve ser copiada do painel Supabase; não monte host, usuário ou pooler manualmente. Exija SSL e faça percent-encoding de caracteres reservados da senha.

## Verificações

O conector Supabase MCP do assistente é separado da `DATABASE_URL` do Django. Consultas de diagnóstico devem ler apenas as colunas necessárias, incluir `LIMIT` e paginar resultados extensos. Prefira leitura.

`manage.py check` valida a configuração Django, não a conexão real. Para testar a conexão sem escrita, com `.env` configurado:

```powershell
.\.venv\Scripts\python.exe manage.py shell -c "from django.db import connection; connection.ensure_connection(); print('Conectado:', connection.vendor)"
```

Antes de produção, rode também:

```bash
python manage.py check --deploy
```

## Schema e operações

- Models e migrations Django versionadas são a fonte de verdade do schema.
- DDL via Supabase MCP precisa ser refletido nas migrations para evitar divergência.
- Aplique `migrate` somente no ambiente autorizado e após revisar a migration.
- Testes de integração usam banco isolado e dados sintéticos.
- Não copie dados reais de estudantes para desenvolvimento.
- Antes de uma mudança de produção, exija autorização explícita e revise backup, impacto e reversão.
- Uploads de usuários não devem ser gravados no filesystem efêmero do Render; quando existirem, deverão usar armazenamento de objetos planejado separadamente.

## Hospedagem relacionada

O plano completo de Render, Gunicorn, WhiteNoise, build, variáveis e Resend está em [`PLANO_ARQUITETURA_DEPLOY_EMAIL.md`](PLANO_ARQUITETURA_DEPLOY_EMAIL.md). O Render gratuito é adequado para protótipo/homologação, mas pode suspender o serviço por inatividade e não deve ser tratado como garantia de produção contínua.

Referências: [conectar ao PostgreSQL](https://supabase.com/docs/guides/database/connecting-to-postgres) · [SSL](https://supabase.com/docs/guides/database/psql)
