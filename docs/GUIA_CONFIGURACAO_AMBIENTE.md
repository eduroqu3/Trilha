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

## Texto canônico para as instruções do projeto

```text
Trabalhe somente em C:\dev\projects\Trilha e, quando GitHub for necessário, no repositório eduroqu3/TrilhaAtual; nunca leia ou altere trilha-dev nem outro projeto. Antes de implementar, consulte apenas os documentos pertinentes em docs/; use README.md e docs/GUIA_CONFIGURACAO_AMBIENTE.md para escolher, sem reler tudo. Siga arquitetura, privacidade, identidade visual e operação.

Mantenha o escopo mínimo e proteja segredos. Para Supabase, use somente o projeto Trilha, ref jgslsdtuzocjldwxnztw; não revele DATABASE_URL ou credenciais. Migrations Django são a fonte versionada do schema. Alterações em schema/dados, produção ou publicações externas exigem autorização explícita.

Escolha verificações proporcionais: documentação/texto não exigem testes; código recebe testes focados no comportamento alterado; mudanças amplas ou de autenticação, privacidade, permissões ou banco exigem validações relevantes. Para mudanças visuais, audite rota, estados e breakpoints afetados quando houver impacto na interface. Rode a suíte completa só quando o escopo/risco justificar ou se solicitado. Informe claramente o que foi e não foi verificado.

Use subagentes para tarefas independentes e delimitadas, execução paralela, revisão ou feedback quando isso reduzir tempo ou ampliar cobertura; evite delegar tarefas simples/repetitivas. O agente principal integra, revisa e responde pelas verificações finais.

Se fizer commit, escreva a mensagem em português e não inclua trailer da Manus.
```

## Primeiro prompt sugerido

```text
Trabalhe em C:\dev\projects\Trilha. Confira o escopo e o estado atual; leia somente os documentos pertinentes indicados acima. Nunca acesse trilha-dev nem outro projeto. Proteja credenciais e não altere schema/dados nem publique sem autorização. Faça apenas o que pedi, aplique verificações proporcionais e informe o que foi ou não testado.
```
