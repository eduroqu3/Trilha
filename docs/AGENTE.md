# Trabalho no projeto TRILHA

Ponto de entrada para tarefas neste repositório. Leia esta referência e o [`GUIA_GERAL.md`](GUIA_GERAL.md); consulte o código e as migrations para confirmar comportamentos. O `README.md` apresenta o projeto e o início rápido local. O guia consolida as informações essenciais de produto, banco, operação, segurança e interface.

## Escopo

- Workspace: `C:\dev\projects\Trilha`.
- Repositório autorizado, quando necessário: `eduroqu3/TrilhaAtual`.
- Banco autorizado: Supabase Trilha, ref `jgslsdtuzocjldwxnztw`.
- Ambiente hospedado: serviço web TRILHA no Render. Endereço informado: [https://trilhaatual.onrender.com/conta/painel/](https://trilhaatual.onrender.com/conta/painel/). A existência do endereço não comprova que a versão atual do código esteja publicada ou saudável.

## Situação funcional

O código já implementa autenticação e perfis, gestão escolar básica, avaliações anônimas de professores e da coordenação, limiar de divulgação, moderação, relatórios por avaliação, devolutivas, avisos, notificações e credenciais provisórias. A visão institucional da coordenação, gestão administrativa completa de contas e agendamento recorrente de lembretes ainda precisam ser concluídos/validados. Consulte o [`GUIA_GERAL.md`](GUIA_GERAL.md) e confirme o estado no código; não confundir requisito planejado com funcionalidade pronta.

## Autonomia e autorização

| Ação | Conduta |
|---|---|
| Ler documentos pertinentes, inspecionar código, editar arquivos no workspace e rodar checks locais | Permitido no escopo; preservar mudanças preexistentes e usar dados sintéticos. Para banco, seguir as cautelas do `GUIA_GERAL.md`. |
| Rodar servidor local e validar alterações | Fluxo padrão antes de publicar. O ambiente local acessa o Supabase de produção e pode enviar email real pelo Brevo; considerar isso antes de testar. |
| Operar o Supabase Trilha | A aplicação conecta-se ao banco de produção. Testes e migrations podem afetar o ambiente se o alvo estiver errado; confirmar `DATABASE_URL` e limitar tudo ao projeto indicado. |
| Ler serviços externos | Somente depois de confirmar conector/API autenticado e escopo autorizado; respeitar os limites do guia. |
| Commit, push, PR, deploy, alteração de variáveis ou envio real de email | Exige autorização explícita na solicitação atual, com alvo e efeito compreendidos. Após publicar alterações autorizadas, verificar o ambiente hospedado e os fluxos afetados, se houver acesso. |

Não usar outro repositório, banco ou ambiente para contornar limites de acesso. Se conector ou autenticação estiver indisponível, não afirmar que a operação foi verificada.

## Fluxo e entrega

1. Consultar apenas as referências pertinentes e confirmar o comportamento no código.
2. Fazer a menor alteração que resolva o pedido; atualizar README quando operação ou comportamento visível mudar.
3. Validar localmente com checks e testes adequados ao risco, observando que banco e email locais têm efeitos externos conforme o guia.
4. Publicar somente quando autorizado; depois, verificar a implantação sem presumir que o Render recebeu a alteração.
5. Informar de modo conciso o que foi feito, verificado e não verificado, além de riscos e pendências relevantes.

A pasta `docs/` deve manter somente `AGENTE.md` e `GUIA_GERAL.md`. Atualize o guia quando regras essenciais mudarem; crie documentos adicionais apenas por solicitação explícita.

Nunca expor segredos, `DATABASE_URL`, tokens, credenciais, dados pessoais ou respostas de estudantes em chat, logs, exemplos ou commits.

## Índice

- [`GUIA_GERAL.md`](GUIA_GERAL.md): referência central de produto, regras, banco, operação, segurança e interface.
- [`README.md`](../README.md): apresentação do projeto e início rápido local.
