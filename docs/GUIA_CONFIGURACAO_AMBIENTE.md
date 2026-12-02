# Guia de ambiente e instruções do agente

## Escopo e conexões

- Abra somente `C:\dev\projects\Trilha`. O repositório GitHub, quando necessário, é `eduroqu3/TrilhaAtual`.
- Supabase é necessário apenas para tarefas de banco/projeto: use somente **Trilha**, ref `jgslsdtuzocjldwxnztw`. Nunca leia ou altere `trilha-dev` nem outros projetos.
- GitHub só é necessário para tarefas que envolvam o repositório; navegador só para ações que dependam de interação ou autorização manual.
- A conexão MCP do assistente não é a conexão do Django. A aplicação usa PostgreSQL por `DATABASE_URL`, em `.env` local ou no cofre de segredos da implantação. Nunca envie a URL preenchida ou senha pelo chat. Veja `docs/CONEXAO_SUPABASE.md`.

## Qual documento consultar

Leia somente o que se aplica à tarefa:

- Requisitos, papéis, fluxos e privacidade do produto: `docs/SISTEMA_INTERNO.md`.
- Templates, CSS, componentes, imagens e acessibilidade: `docs/IDENTIDADE_VISUAL.md`.
- PostgreSQL, Supabase, migrations ou conexão Django: `docs/CONEXAO_SUPABASE.md`.
- Ambiente, escopo e instruções do agente: este guia.
