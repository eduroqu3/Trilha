# Guia de ambiente e instruções do agente

Este é o mapa enxuto para trabalhar no TRILHA. O README é a referência operacional viva; este arquivo registra escopo, fontes e regras que evitam consultas desnecessárias.

## Workspace e limites

- Diretório único de trabalho: `C:\dev\projects\Trilha`.
- Repositório GitHub relacionado, somente quando necessário: `eduroqu3/TrilhaAtual`.
- Projeto Supabase autorizado: **Trilha**, ref `jgslsdtuzocjldwxnztw`.
- Render: Web Service que executa o repositório com `bash build.sh` e Gunicorn.
- Navegador: somente para ações que exigem interação ou autorização manual; não é necessário para ler arquivos locais.
- Não usar, consultar ou alterar outro projeto Supabase, outro repositório ou outro ambiente sem autorização explícita.

Alterações locais no workspace são permitidas dentro do escopo da tarefa. GitHub, Render, Supabase, migrations de produção, dados e publicações externas exigem ação explícita quando tiverem efeito externo. Segredos permanecem fora do Git e não devem aparecer em chat, logs ou documentação.

## Fontes e função de cada arquivo

| Fonte | Papel |
|---|---|
| `README.md` | comandos, arquitetura e estado operacional atual |
| `docs/SISTEMA_INTERNO.md` | requisitos de produto, papéis e privacidade |
| `docs/CONEXAO_SUPABASE.md` | banco autorizado e regras de conexão/teste |
| `docs/IDENTIDADE_VISUAL.md` | identidade e acessibilidade da interface |
| `config/settings/base.py` | defaults compartilhados, banco, staticfiles e logging |
| `config/settings/local.py` | `.env`, desenvolvimento e exigência de PostgreSQL |
| `config/settings/production.py` | Render, HTTPS, hosts, cookies e pooler IPv4 |
| `render.yaml` | configuração declarativa do serviço e variáveis não secretas |
| `build.sh` | instalação, `check --deploy` e coleta de estáticos |
| `requirements.txt` | dependências e versões fixadas |
| `.env.local.example` | nomes e valores-modelo seguros para ambiente local |
| `.env.render.example` | nomes e valores-modelo seguros para o ambiente Render |
| `.python-version` | versão Python usada pelo Render e pelo desenvolvimento |
| `accounts/migrations/` | schema versionado; fonte de verdade do banco |

Não há `AGENTS.md` no repositório. Não criar documentação paralela para o agente sem necessidade: atualizações gerais devem ir no README; `docs/` permanece com estes quatro documentos estáveis.

## Regras de execução

1. Leia somente o documento acima pertinente à tarefa antes de implementar.
2. Use PostgreSQL do Supabase Trilha via `DATABASE_URL` em todos os ambientes, checks e testes. **SQLite não é permitido**; a configuração base falha se `DATABASE_URL` não existir.
3. Use dados sintéticos; nunca copie dados de estudantes.
4. Teste cada alteração antes da entrega: código recebe testes focados; alterações de autenticação, privacidade, permissões ou banco exigem validações adicionais; alterações de interface exigem revisão de rota, estados e breakpoints. Quando o fluxo do usuário for afetado, faça também uma simulação manual na aplicação verdadeira, local ou hospedada conforme o escopo.
5. Migrations Django são a fonte do schema. Não aplique migrations, altere produção ou publique mudanças sem autorização explícita.
6. Priorize velocidade hospedada e respostas rápidas nas ações principais: consultas eficientes, conexões reutilizadas, estáticos comprimidos e observabilidade sem dados sensíveis.
7. Atualize o README quando o comportamento ou a operação mudar. Não registre no README uma decisão ainda não implementada.
8. Preserve anonimato, criptografia em trânsito e proteção dos dados importantes; nunca exponha dados pessoais, respostas, credenciais, tokens ou URLs secretas.
9. Busque a maior eficiência de trabalho e entregas concisas. Use subagentes somente para unidades independentes quando houver ganho real de tempo, cobertura ou revisão; o agente principal integra e valida o resultado.

## Comandos essenciais

```powershell
python manage.py check --settings=config.settings.local
python manage.py test accounts --noinput --settings=config.settings.local
python manage.py shell --settings=config.settings.local -c "from django.db import connection; connection.ensure_connection(); print(connection.vendor)"
```

Para produção, o `build.sh` executa `check --deploy` e `collectstatic`; migrations ficam separadas. O start atual é Gunicorn com dois workers, timeout de 120 s e `--preload`. O Render gratuito pode suspender o serviço e gerar cold start; isso deve ser considerado ao medir desempenho.

## Conectores e acessos

- **Arquivos locais:** leitura e edição no workspace acima.
- **Git/GitHub:** usar o repositório `eduroqu3/TrilhaAtual` quando necessário; confirmar acesso antes de operações remotas e nunca presumir que a API está disponível só porque o remoto Git existe.
- **Supabase:** usar somente Trilha, ref `jgslsdtuzocjldwxnztw`; consultas de diagnóstico devem ser somente leitura, limitadas às colunas necessárias e com `LIMIT`; DDL/DML e migrations exigem autorização.
- **Render:** usar o conector autenticado e um `workspaceId` confirmado; consultar configuração, logs e métricas quando necessário, mas alterações de serviço, variáveis ou deploy exigem autorização.
- **Email/Brevo API:** usar `accounts.email_backend.BrevoEmailBackend`, que envia por HTTPS para `https://api.brevo.com/v3/smtp/email` em desenvolvimento e produção. `BREVO_API_KEY` fica somente no `.env` local ignorado pelo Git ou no ambiente hospedado; o remetente de `DEFAULT_FROM_EMAIL` precisa estar verificado no Brevo. Não presumir envio real nem inventar credenciais.
- Se um conector ou API estiver indisponível, registrar a limitação e não afirmar que a operação foi verificada.
