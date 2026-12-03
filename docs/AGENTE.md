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
| Ler documentos pertinentes, inspecionar código, editar arquivos no workspace e rodar checks/testes locais com dados sintéticos | Pode fazer dentro do escopo se não houver escrita em serviço externo; testes que criem banco/schema seguem `BANCO_DADOS.md`. |
| Rodar servidor local | Pode fazer; o backend local de email usa a API real do Brevo, portanto não provoque envios reais sem autorização. |
| Ler serviços externos | Só após confirmar que o conector/API está autenticado e autorizado; siga `AMBIENTE.md` e `BANCO_DADOS.md`. |
| Commit, push, PR, deploy, migrations, DDL/DML, alteração de variáveis de ambiente, envio real de email ou escrita por conector | Exige autorização explícita na solicitação atual, com alvo e efeito compreendidos. |

Decida sem perguntar quando a ação for local, reversível e de baixo risco. Pergunte antes de efeitos externos, difíceis de reverter, ou quando uma ambiguidade puder alterar dados, acesso, custo ou publicação. Use uma pergunta curta: **“Posso executar [ação] em [alvo]? Isso [efeito/risco].”**

## Fluxo e entrega

1. Consulte somente o documento necessário antes de implementar.
2. Faça a menor alteração que resolva o pedido e preserve mudanças preexistentes do usuário.
3. Valide conforme o risco; não alegue verificações que não foram feitas.
4. Informe, de forma concisa: **feito**, **verificado**, **não verificado** e **riscos/pendências**.

Use subagentes somente para partes independentes que tragam ganho concreto de tempo, cobertura ou revisão. O agente principal integra e valida o resultado.

O `README.md` é a referência operacional viva e deve acompanhar mudanças de comportamento ou operação. `docs/` contém somente cinco referências; o índice abaixo lista as outras quatro. Mantenha-as focadas e altere-as apenas quando a regra correspondente mudar. Não crie documentos adicionais sem pedido explícito.

Nunca exponha segredos, `DATABASE_URL`, tokens, credenciais, dados pessoais ou respostas de estudantes em chat, logs, exemplos ou commits.

## Índice

- [`AMBIENTE.md`](AMBIENTE.md): stack, configuração, deploy e conectores.
- [`BANCO_DADOS.md`](BANCO_DADOS.md): PostgreSQL, schema, dados de teste e MER inicial orientador.
- [`PRODUTO.md`](PRODUTO.md): planejamento funcional do sistema de avaliação a ser construído, papéis, fluxos e privacidade.
- [`INTERFACE.md`](INTERFACE.md): identidade visual, componentes e acessibilidade.
