# AGENTE — TRILHA

Ponto de entrada por tarefa. Leia este arquivo primeiro; em seguida, o guia pertinente (`GUIA_PRODUTO.md` ou `GUIA_TECNICO.md`). O `README.md` é voltado ao usuário final.

## Escopo

- Workspace: `C:\dev\projects\Trilha`.
- Repositório autorizado (quando necessário): `eduroqu3/TrilhaAtual`.
- Banco autorizado: Supabase Trilha, ref `jgslsdtuzocjldwxnztw`, via `DATABASE_URL`;
  dedicado exclusivamente a testes e dados sintéticos/temporários, nunca produção real.
- Ambiente hospedado: Render, área interna em
  [https://trilhaatual.onrender.com/conta/painel/](https://trilhaatual.onrender.com/conta/painel/).
  A URL não comprova que a versão atual esteja publicada ou saudável.

## Situação funcional

O código implementa autenticação e perfis, gestão escolar, avaliações anônimas de professores e da coordenação, limiar de divulgação, moderação, relatórios por avaliação, devolutivas, avisos, notificações e credenciais provisórias.

Em 03/12/2026, o Render confirmou deploy `live` em `master` e a área interna foi revalidada nos três perfis com dados sintéticos. Permanecem a validar a visão institucional da coordenação, a gestão administrativa completa de contas, o agendamento dos lembretes, a acessibilidade formal e a experiência mobile. RLS está desabilitado nas tabelas públicas: não habilitar acesso direto do navegador sem políticas definidas e testadas.
Não confundir requisito planejado com funcionalidade pronta.

## Autonomia

| Ação | Conduta |
|---|---|
| Ler docs, inspecionar código, editar workspace, rodar checks locais | Permitido; preservar mudanças preexistentes; dados sintéticos |
| Rodar servidor local | Permitido; o Supabase é ambiente sintético de teste; email/Brevo ainda pode enviar mensagens reais |
| Testes e migrations | Confirmar `DATABASE_URL`; testes usam banco temporário `test_`; migrations podem alterar schema e devem ser revisadas |
| `seed_synthetic_data --reset-all` | Permitido somente na ref autorizada e com `--confirm-project-ref`; apaga dados das tabelas Django geridas em `public`, preserva schema e `django_migrations`, depois repopula dados sintéticos |
| Serviços externos | Somente com conector/API autenticado e escopo confirmado |
| Commit, push, PR, deploy, alterar vars, envio real de email | Exige autorização explícita na mensagem atual |

Não contornar limites usando outro repo, banco ou ambiente. Se conector ou autenticação estiver indisponível, não afirmar que a operação foi verificada.

## Fluxo

1. Ler este arquivo e o guia pertinente (se necessário para a tarefa); confirmar comportamento no código e nas migrations.
2. Fazer a menor alteração que resolva o pedido; atualizar o README se comportamento ou operação mudar.
3. Validar com checks e testes adequados ao risco (banco e email locais têm efeito externo).
4. Publicar somente se autorizado; depois, verificar o deploy sem presumir que o Render recebeu.
5. Reportar feito / verificado / não verificado / riscos / pendências.

## Nunca

- Expor segredos, `DATABASE_URL`, tokens, credenciais, dados pessoais ou respostas de estudantes em chat, logs, exemplos ou commits.
- Alterar `docs/` sem aval explícito; criar documentos extras sem solicitação.
- Usar outro repositório, banco ou ambiente para contornar limites.
- Não dropar, recriar ou modificar a estrutura das tabelas; o reset do seed remove somente linhas de dados.

## Índice

- [`GUIA_PRODUTO.md`](GUIA_PRODUTO.md): regras de negócio, perfis, avaliações, anonimato, comunicação.
- [`GUIA_TECNICO.md`](GUIA_TECNICO.md): stack, banco, ambientes, segurança, interface.
- [`README.md`](../README.md): apresentação e início rápido local.
