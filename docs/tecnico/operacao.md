# Operação

Este documento descreve como a TRILHA é configurada e publicada, quais comandos mantêm o banco em dia e o que observar para confirmar que o serviço está saudável.

## 1. Ambientes

| Ambiente | Configuração | Banco | Email |
| --- | --- | --- | --- |
| Local | `config.settings.local` | PostgreSQL definido em `DATABASE_URL` | Console (recomendado) ou API do Brevo |
| Publicado | `config.settings.production` | Supabase Trilha | API do Brevo |

O serviço publicado é um Web Service do Render, declarado em `render.yaml`, com domínio próprio `https://trilhaatual.onrender.com`. O plano é gratuito: a instância hiberna após um período sem visitas e a primeira requisição pode demorar alguns segundos.

## 2. Variáveis de ambiente

O arquivo `.env.local.example` serve de modelo para o ambiente local e `.env.render.example` para o Render. O arquivo `.env` nunca é versionado.

| Variável | Obrigatória | Uso |
| --- | --- | --- |
| `DJANGO_SETTINGS_MODULE` | Sim | `config.settings.local` ou `config.settings.production` |
| `DJANGO_SECRET_KEY` | Sim | Assinatura de sessões, convites e tokens |
| `DEBUG` | Não | `False` em produção |
| `ALLOWED_HOSTS` | Sim em produção | Hosts aceitos, separados por vírgula |
| `CSRF_TRUSTED_ORIGINS` | Sim em produção | Origens HTTPS confiáveis |
| `DATABASE_URL` | Sim | Conexão PostgreSQL do Supabase |
| `DATABASE_CONN_MAX_AGE` | Não | Tempo de vida da conexão (300 s em produção) |
| `EMAIL_BACKEND` | Sim em produção | `accounts.email_backend.BrevoEmailBackend` |
| `BREVO_API_KEY` | Sim em produção | Chave da API do Brevo |
| `BREVO_API_URL` | Não | Endpoint da API do Brevo |
| `EMAIL_TIMEOUT` | Não | Tempo limite do envio, em segundos |
| `DEFAULT_FROM_EMAIL` | Sim em produção | Remetente verificado no Brevo |
| `PUBLIC_BASE_URL` | Sim em produção | URL HTTPS pública usada nos links dos emails |
| `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_*` | Não | Endurecimento HTTPS (ativos em produção) |

A configuração de produção valida esses valores na importação: se algum obrigatório faltar, o processo não inicia.

## 3. Build e deploy

O `render.yaml` define:

```text
buildCommand: bash build.sh
startCommand: gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --preload
```

O `build.sh` executa três passos:

1. instala as dependências de `requirements.txt`;
2. roda `python manage.py check --deploy`;
3. coleta os estáticos com `collectstatic`.

O deploy é automático a cada push na branch configurada no serviço (`ProjetoFinal`). O build não aplica migrações: quando houver migração nova, ela deve ser aplicada ao banco antes ou logo depois da publicação, conforme a seção seguinte.

### Ordem recomendada para uma alteração de schema

1. Gerar e revisar a migração localmente.
2. Aplicar no banco do Supabase (`python manage.py migrate`) com `DJANGO_SETTINGS_MODULE=config.settings.local`.
3. Enviar o código para a branch publicada.
4. Acompanhar o deploy até o estado `live` e conferir a aplicação.

## 4. Banco de dados

- O banco é o projeto Supabase **Trilha** (`jgslsdtuzocjldwxnztw`), acessado pela `DATABASE_URL`.
- A conexão direta do Supabase é convertida automaticamente para o pooler de São Paulo em produção.
- O schema tem 34 tabelas com RLS habilitado e nenhuma política pública (ver [Modelo de dados](modelo-de-dados.md)).
- As 13 migrações da aplicação estão aplicadas.
- Verificação rápida: `python manage.py showmigrations accounts` e `python manage.py check_rls`.

## 5. Seed de demonstração

O comando `seed_synthetic_data` recria um cenário escolar completo com dados fictícios: escolas, pessoas, turmas, disciplinas, ciclos, avaliações, participações, respostas, comentários, avisos, devolutivas e entregas de email registradas.

Ele tem duas formas de execução:

| Forma | Condição | Efeito |
| --- | --- | --- |
| `python manage.py seed_synthetic_data` | Somente banco de teste (`test_*`) dentro de transação | Popula o banco temporário dos testes |
| `python manage.py seed_synthetic_data --reset-all --confirm-project-ref jgslsdtuzocjldwxnztw` | Somente o projeto Supabase Trilha | Limpa as tabelas da aplicação e repovoa o cenário |

A execução com `--reset-all` preserva o schema e as migrações e não envia emails. Ela apaga os dados existentes, então deve ser usada apenas quando a substituição do conteúdo for intencional.

O comando cria a conta administrativa `eduardo.v.roque@aluno.senai.br`, coordenações e demais perfis com a senha `Trilha123`, além da escola dedicada à apresentação por QR Code.

Os emails das contas sintéticas são montados com `slugify` a partir de cada parte do nome, então nomes acentuados geram endereços sem acento (`andre.figueiredo@...`). Isso mantém todas as contas compatíveis com o campo de email do formulário de entrada.

## 6. Monitoramento e verificação

| Verificação | Como fazer |
| --- | --- |
| Serviço no ar | Abrir `https://trilhaatual.onrender.com` e a página `/conta/entrar/` |
| Deploy | Acompanhar o evento do serviço no Render até o estado `live` |
| Configuração | `python manage.py check` e `python manage.py check --deploy` |
| Migrações | `python manage.py showmigrations accounts` |
| RLS | `python manage.py check_rls --probe` |
| Emails | Consultar `comunicacao_entregas_email` e o log `email_delivery` |
| Erros | Logs do serviço no Render, que registram requisições com erro sem conteúdo sensível |

A aplicação publica logs em `django.request`, `accounts` e `accounts.email`; o log de autenticação `accounts.auth_timing` registra o tempo de validação do login sem identificar a pessoa.

## 7. Situações comuns

**A primeira visita demora.** O plano gratuito hiberna o serviço; a primeira requisição após inatividade aquece a instância.

**O login é recusado.** Confira status da conta e da escola; contas pendentes, desativadas ou com email não confirmado não entram. A coordenação pode gerar uma credencial provisória.

**O email não chega.** Verifique se o remetente está verificado no Brevo, se a `BREVO_API_KEY` está configurada e se a entrega correspondente está como `failed`, com a mensagem técnica registrada.

**O deploy falhou.** Leia o log do build no Render; os passos do `build.sh` mostram se a falha foi de dependência, de configuração (`check --deploy`) ou de estáticos.

**O serviço responde com erro 500.** Consulte os logs do Render; a página de erro mantém a identidade visual e não expõe detalhes técnicos ao visitante.
