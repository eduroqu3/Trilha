# Guia de ambiente e instruções do agente

## Escopo e conexões

- Abra somente `C:\dev\projects\Trilha`. O repositório GitHub, quando necessário, é `eduroqu3/TrilhaAtual`.
- Supabase é necessário apenas para tarefas de banco/projeto: use somente **Trilha**, ref `jgslsdtuzocjldwxnztw`. Nunca leia ou altere `trilha-dev` nem outros projetos.
- GitHub só é necessário para tarefas que envolvam o repositório; navegador só para ações que dependam de interação ou autorização manual.
- A aplicação usa PostgreSQL por `DATABASE_URL`, em `.env` local ou no cofre de segredos da implantação. Nunca envie a URL preenchida, senha, API key ou outro segredo pelo chat.
- O deploy previsto é um Web Service no Render. O email transacional previsto usa Resend pela API HTTPS; SMTP não é o caminho do plano gratuito do Render.

## Planejamento consolidado

Consulte [`PLANO_ARQUITETURA_DEPLOY_EMAIL.md`](PLANO_ARQUITETURA_DEPLOY_EMAIL.md) antes de implementar estrutura, deploy, email ou novas entidades. Ele contém a estrutura de pastas final prevista, o schema principal, comandos de build/start, variáveis de ambiente, responsabilidades das bibliotecas e ordem de implementação.

## Qual documento consultar

Leia somente o que se aplica à tarefa:

- Requisitos, papéis, fluxos, privacidade e estado do produto: `docs/SISTEMA_INTERNO.md`.
- Arquitetura, banco futuro, Render, Gunicorn, WhiteNoise e email: `docs/PLANO_ARQUITETURA_DEPLOY_EMAIL.md`.
- Templates, CSS, componentes, imagens e acessibilidade: `docs/IDENTIDADE_VISUAL.md`.
- PostgreSQL, Supabase, migrations ou conexão Django: `docs/CONEXAO_SUPABASE.md`.
- Ambiente, escopo e instruções do agente: este guia.

## Regras de operação

- Migrations Django versionadas são a fonte de verdade do schema.
- Não aplique migrations em produção, altere dados ou publique mudanças externas sem autorização explícita.
- Use dados sintéticos nos testes; não copie dados reais de estudantes.
- Rode `python manage.py check --deploy` antes de uma implantação.
- Em produção, use `DEBUG=False`, `ALLOWED_HOSTS`, HTTPS, cookies seguros e segredos fora do Git.
- O build do Render usa `bash build.sh`, que executa `check --deploy` e `collectstatic`; migrations ficam separadas e exigem autorização explícita.
