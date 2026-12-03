# Agente TRILHA

Ponto de entrada para o trabalho neste repositório. Leia este arquivo e somente a referência pertinente à tarefa; consulte o `README.md` para operação vigente e o código para confirmar comportamento. `PRODUTO.md` contém o planejamento funcional do sistema de avaliação a ser construído; `BANCO_DADOS.md` inclui o MER inicial que orienta a modelagem futura.

## Escopo

- Workspace: `C:\dev\projects\Trilha`.
- Repositório autorizado, quando necessário: `eduroqu3/TrilhaAtual`.
- Banco autorizado: Supabase Trilha, ref `jgslsdtuzocjldwxnztw`.
- Ambiente hospedado: Web Service TRILHA no Render. Não use outro repositório, projeto de banco ou ambiente sem autorização explícita.

## Autonomia e autorização

| Ação | Conduta |
|---|---|
| Ler documentos pertinentes, inspecionar código, editar arquivos no workspace e rodar checks/testes locais | Pode fazer dentro do escopo; use dados sintéticos e consulte `BANCO_DADOS.md` para qualquer operação de banco. |
| Rodar o servidor local e validar alterações | É o caminho padrão antes de publicar. O backend local de email usa a API real do Brevo; configure o backend de console para testes que não devam enviar mensagens reais. |
| Operar o banco Supabase Trilha (`jgslsdtuzocjldwxnztw`) | A aplicação conecta-se ao banco de produção. Conforme autorização do usuário registrada em `BANCO_DADOS.md`, o agente pode executar testes, migrations, alterações de schema/dados e, se necessário, apagar e reconstruir o banco sem pedir autorização adicional. Use somente esse projeto e siga o fluxo Django/PostgreSQL documentado. |
| Ler outros serviços externos | Só após confirmar que o conector/API está autenticado e autorizado; siga `AMBIENTE.md`. |
| Commit, push, PR, deploy, alteração de variáveis de ambiente ou envio real de email | Exige autorização explícita na solicitação atual, com alvo e efeito compreendidos. Após subir alterações autorizadas ao repositório, faça uma verificação rápida da aplicação hospedada. |

Decida sem perguntar dentro das autorizações acima. Para ações externas que não estejam cobertas por elas, ou quando houver ambiguidade sobre alvo, acesso, custo ou publicação, peça esclarecimento antes de agir.

## Fluxo e entrega

1. Consulte somente os documentos pertinentes antes de implementar.
2. Faça a menor alteração que resolva o pedido e preserve mudanças preexistentes do usuário.
3. Valide primeiro no ambiente local, com checks e testes rápidos apropriados; não dependa de commit ou auto-deploy para validar o trabalho durante o desenvolvimento.
4. Depois de alterações autorizadas subirem ao repositório, faça uma verificação rápida na aplicação hospedada e compare o resultado com o ambiente local.
5. Informe, de forma concisa: **feito**, **verificado**, **não verificado** e **riscos/pendências**.

Use subagentes somente para partes independentes que tragam ganho concreto de tempo, cobertura ou revisão. O agente principal integra e valida o resultado.

O `README.md` é a referência de operação e uso voltada ao cliente e deve acompanhar mudanças de comportamento visíveis a ele. `docs/` contém somente cinco referências; o índice abaixo lista as outras quatro. Mantenha-as focadas e atualize cada referência interna quando a regra correspondente mudar. Não crie documentos adicionais sem pedido explícito.

Nunca exponha segredos, `DATABASE_URL`, tokens, credenciais, dados pessoais ou respostas de estudantes em chat, logs, exemplos ou commits.

## Índice

- [`AMBIENTE.md`](AMBIENTE.md): stack, configuração, deploy e conectores.
- [`BANCO_DADOS.md`](BANCO_DADOS.md): PostgreSQL, schema, dados de teste e MER inicial orientador.
- [`PRODUTO.md`](PRODUTO.md): planejamento funcional do sistema de avaliação a ser construído, papéis, fluxos e privacidade.
- [`INTERFACE.md`](INTERFACE.md): identidade visual, componentes e acessibilidade.
