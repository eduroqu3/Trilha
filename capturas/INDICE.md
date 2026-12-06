# Capturas de tela da TRILHA

Conjunto refeito em 06/12/2026 contra o servidor local de demonstração
(`config.settings.demo`), ligado apenas ao PostgreSQL portátil `trilha_demo`
(127.0.0.1:55432). Todas as capturas usam o cenário sintético da
"Escola Horizonte": 48 estudantes, 6 docentes, 6 turmas, 6 disciplinas e três
ciclos (1º Ciclo · 2026 aberto, 2º Ciclo · 2025 encerrado e 3º Ciclo · 2026 em
rascunho). Nenhum dado real, nenhum e-mail externo e nenhuma gravação no banco
de produção.

As capturas antigas saíram da pasta porque não refletiam mais a interface atual;
a cópia de segurança ficou fora do projeto, em `C:\dev\demo-work\capturas-antigas`.

Cada tela tem duas versões: `-1440.png` (desktop, 1440 px) e `-390.png`
(celular, 390 px). O cadastro público e a recuperação de senha foram capturados
apenas no desktop.

Para refazer tudo:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_demo_local.ps1
$env:DATABASE_URL="postgresql://postgres@127.0.0.1:55432/trilha_demo"
.venv\Scripts\python.exe scripts\seed_demo_local.py
.venv\Scripts\python.exe scripts\capture_ui.py
.venv\Scripts\python.exe scripts\capture_errors_and_emails.py
.venv\Scripts\python.exe scripts\build_miro_export.py
```

O script também grava `capturas.json` (arquivo, URL e viewport de cada tela) e
`console-errors.json` (erros de console; a última rodada terminou com zero).

## Telas capturadas

| Tela | Arquivo base | Rota | Versão celular |
| --- | --- | --- | --- |
| `landing` | `landing-1440.png` | `/` | sim |
| `login` | `login-1440.png` | `/conta/entrar/` | sim |
| `cadastro` | `cadastro-1440.png` | `/conta/criar-conta/` | não |
| `recuperar-senha` | `recuperar-senha-1440.png` | `/conta/senha/redefinir/` | não |
| `coordenacao-painel` | `coordenacao-painel-1440.png` | `/conta/painel/` | sim |
| `coordenacao-painel-ajuda` | `coordenacao-painel-ajuda-1440.png` | `/conta/painel/` | sim |
| `coordenacao-perfil` | `coordenacao-perfil-1440.png` | `/conta/perfil/` | sim |
| `coordenacao-escola` | `coordenacao-escola-1440.png` | `/conta/escola/` | sim |
| `coordenacao-usuarios` | `coordenacao-usuarios-1440.png` | `/conta/usuarios/` | sim |
| `coordenacao-convite` | `coordenacao-convite-1440.png` | `/conta/convidar/` | sim |
| `coordenacao-usuario-editar` | `coordenacao-usuario-editar-1440.png` | `/conta/usuarios/180/editar/` | sim |
| `coordenacao-estrutura` | `coordenacao-estrutura-1440.png` | `/conta/estrutura/` | sim |
| `coordenacao-estrutura-turma-nova` | `coordenacao-estrutura-turma-nova-1440.png` | `/conta/estrutura/turmas/criar/` | sim |
| `coordenacao-estrutura-disciplina-nova` | `coordenacao-estrutura-disciplina-nova-1440.png` | `/conta/estrutura/disciplinas/criar/` | sim |
| `coordenacao-estrutura-vinculo-novo` | `coordenacao-estrutura-vinculo-novo-1440.png` | `/conta/estrutura/vinculos/criar/` | sim |
| `coordenacao-ciclos` | `coordenacao-ciclos-1440.png` | `/conta/ciclos/` | sim |
| `coordenacao-ciclo-detalhe` | `coordenacao-ciclo-detalhe-1440.png` | `/conta/ciclos/10/` | sim |
| `coordenacao-ciclo-rascunho` | `coordenacao-ciclo-rascunho-1440.png` | `/conta/ciclos/12/` | sim |
| `coordenacao-ciclo-novo` | `coordenacao-ciclo-novo-1440.png` | `/conta/ciclos/novo/` | sim |
| `coordenacao-ciclo-questionario` | `coordenacao-ciclo-questionario-1440.png` | `/conta/ciclos/12/configurar/questionario/` | sim |
| `coordenacao-ciclo-participantes` | `coordenacao-ciclo-participantes-1440.png` | `/conta/ciclos/12/configurar/vinculos/` | sim |
| `coordenacao-ciclo-revisao` | `coordenacao-ciclo-revisao-1440.png` | `/conta/ciclos/12/configurar/revisao/` | sim |
| `coordenacao-ciclo-previa` | `coordenacao-ciclo-previa-1440.png` | `/conta/ciclos/12/questionario/previa/` | sim |
| `coordenacao-resultados` | `coordenacao-resultados-1440.png` | `/conta/resultados/` | sim |
| `coordenacao-resultados-vinculo` | `coordenacao-resultados-vinculo-1440.png` | `/conta/resultados/?aba=vinculo` | sim |
| `coordenacao-resultados-professor` | `coordenacao-resultados-professor-1440.png` | `/conta/resultados/?aba=professor` | sim |
| `coordenacao-resultados-disciplina` | `coordenacao-resultados-disciplina-1440.png` | `/conta/resultados/?aba=disciplina` | sim |
| `coordenacao-resultados-turma` | `coordenacao-resultados-turma-1440.png` | `/conta/resultados/?aba=turma` | sim |
| `coordenacao-resultados-comparar` | `coordenacao-resultados-comparar-1440.png` | `/conta/resultados/?aba=comparar` | sim |
| `coordenacao-resultados-insuficientes` | `coordenacao-resultados-insuficientes-1440.png` | `/conta/avaliacoes/professor/107/resultados/` | sim |
| `coordenacao-moderacao` | `coordenacao-moderacao-1440.png` | `/conta/moderacao/` | sim |
| `coordenacao-lembretes` | `coordenacao-lembretes-1440.png` | `/conta/lembretes/` | sim |
| `coordenacao-lembretes-previa` | `coordenacao-lembretes-previa-1440.png` | `/conta/lembretes/previa/` | sim |
| `coordenacao-devolutivas` | `coordenacao-devolutivas-1440.png` | `/conta/devolutivas/` | sim |
| `coordenacao-devolutiva-detalhe` | `coordenacao-devolutiva-detalhe-1440.png` | `/conta/devolutivas/12/` | sim |
| `coordenacao-devolutiva-nova` | `coordenacao-devolutiva-nova-1440.png` | `/conta/devolutivas/nova/` | sim |
| `coordenacao-avisos` | `coordenacao-avisos-1440.png` | `/conta/avisos/gestao/` | sim |
| `professor-painel` | `professor-painel-1440.png` | `/conta/painel/` | sim |
| `professor-painel-ajuda` | `professor-painel-ajuda-1440.png` | `/conta/painel/` | sim |
| `professor-perfil` | `professor-perfil-1440.png` | `/conta/perfil/` | sim |
| `professor-meus-resultados` | `professor-meus-resultados-1440.png` | `/conta/meus-resultados/` | sim |
| `professor-resultado-avaliacao` | `professor-resultado-avaliacao-1440.png` | `/conta/avaliacoes/professor/85/resultados/` | sim |
| `professor-turmas-e-alunos` | `professor-turmas-e-alunos-1440.png` | `/conta/turmas-e-alunos/` | sim |
| `professor-turma-alunos` | `professor-turma-alunos-1440.png` | `/conta/turmas-e-alunos/` | sim |
| `professor-devolutivas` | `professor-devolutivas-1440.png` | `/conta/devolutivas/` | sim |
| `professor-devolutiva-detalhe` | `professor-devolutiva-detalhe-1440.png` | `/conta/devolutivas/10/` | sim |
| `professor-incluir-aluno` | `professor-incluir-aluno-1440.png` | `/conta/convidar/` | sim |
| `aluno-painel` | `aluno-painel-1440.png` | `/conta/painel/` | sim |
| `aluno-painel-ajuda` | `aluno-painel-ajuda-1440.png` | `/conta/painel/` | sim |
| `aluno-minhas-avaliacoes` | `aluno-minhas-avaliacoes-1440.png` | `/conta/avaliacoes/minhas/` | sim |
| `aluno-avaliacao` | `aluno-avaliacao-1440.png` | `/conta/avaliacoes/professor/95/` | sim |
| `aluno-painel-turmas` | `aluno-painel-turmas-1440.png` | `/conta/painel/` | sim |
| `aluno-painel-avisos` | `aluno-painel-avisos-1440.png` | `/conta/painel/` | sim |
| `aluno-avisos` | `aluno-avisos-1440.png` | `/conta/avisos/` | sim |
| `aluno-perfil` | `aluno-perfil-1440.png` | `/conta/perfil/` | sim |
| `aluno-avaliacao-coordenacao` | `aluno-avaliacao-coordenacao-1440.png` | `/conta/avaliacoes/coordenacao/` | sim |
| `admin-painel` | `admin-painel-1440.png` | `/conta/administracao/` | sim |
| `admin-escolas` | `admin-escolas-1440.png` | `/conta/administracao/escolas/` | sim |
| `admin-escola-detalhe` | `admin-escola-detalhe-1440.png` | `/conta/administracao/escolas/8/` | sim |
| `admin-modo-demonstrativo` | `admin-modo-demonstrativo-1440.png` | `/conta/administracao/modo-demonstrativo/` | sim |
| `admin-cadastros` | `admin-cadastros-1440.png` | `/conta/administracao/cadastros/` | sim |
## O que cada grupo mostra

A visita pública cobre a landing page, o acesso, o pedido de cadastro e a
recuperação de senha. A coordenação percorre painel, escola, pessoas, estrutura
pedagógica, o assistente do ciclo (questionário, participantes, revisão e
prévia), as seis abas de resultados, moderação de comentários, lembretes,
devolutivas e avisos. O professor aparece com painel, perfil, resultados,
turmas e alunos, devolutivas e convite de estudante. O estudante aparece com
painel, minhas avaliações, a avaliação em si, avisos, perfil e a avaliação da
coordenação. A administração fecha o conjunto com painel, escolas, detalhe da
escola, modo demonstrativo e cadastros pendentes.

As rotas de leitura de aviso e de envio de mensagem são POST e por isso não
aparecem como tela.

## Páginas de erro (`capturas/erros`)

Renderizadas pelos handlers reais da aplicação (403, 404 e 500) e pelas views de
convite e confirmação de email, com o servidor de demonstração no ar para
carregar CSS e logo. As versões `-1440.png` e `-390.png` mostram o mesmo
conteúdo em desktop e celular.

| Situação | Arquivo base | Como foi gerada |
| --- | --- | --- |
| 403 · acesso reservado | `erro-403-1440.png` | handler `config.views.error_403` (rota temporária que levanta `PermissionDenied`) |
| 404 · página não encontrada | `erro-404-1440.png` | rota inexistente, tratada por `config.views.not_found_view` |
| 500 · instabilidade temporária | `erro-500-1440.png` | handler `config.views.error_500` (exceção simulada) |
| 410 · convite expirado | `erro-ativacao-expirada-1440.png` | convite criado no banco demo e expirado antes da captura (removido depois) |
| 410 · confirmação de email inválida | `erro-confirmacao-email-invalida-1440.png` | token inválido em `/conta/confirmar-email-escola/` |
| Cadastro aguardando aprovação | `erro-cadastro-pendente-1440.png` | template `accounts/registration_pending.html` com o contexto real |

## Mensagens de email (`capturas/emails`)

Os emails foram renderizados a partir dos templates reais
(`accounts/email_notification.html`, `accounts/invitation_email.html`,
`registration/password_reset_email.html` e `accounts/email_confirmation.html`)
com o mesmo contexto que o `send_once` monta. Os textos são os da aplicação;
nomes de pessoas e turmas vêm do cenário da Escola Horizonte. Cada arquivo tem
versão `-1440.png` (desktop) e `-390.png` (celular), recortadas no cartão do
email.

| Email | Arquivo base | Origem |
| --- | --- | --- |
| Aluno incluído em turma | `email-nova-turma-1440.png` | novo · `invite_view` |
| Convite aceito | `email-convite-aceito-1440.png` | novo · `activate_view` |
| Senha alterada | `email-senha-alterada-1440.png` | novo · `password_change_view` |
| Email de acesso alterado | `email-email-alterado-1440.png` | novo · `admin_email_change_view` |
| Credencial provisória | `email-credencial-provisoria-1440.png` | novo · `temporary_credential_view` |
| Acesso desativado | `email-acesso-desativado-1440.png` | novo · `user_toggle_status_view` |
| Acesso reativado | `email-acesso-reativado-1440.png` | novo · `user_toggle_status_view` |
| Ciclo aberto | `email-ciclo-aberto-1440.png` | novo · `cycle_wizard_view` |
| Resultados liberados | `email-resultados-liberados-1440.png` | novo · `student_evaluation_view` |
| Comentário publicado | `email-comentario-publicado-1440.png` | novo · `moderate_comment_view` |
| Escola desativada | `email-escola-desativada-1440.png` | novo · `admin_school_toggle_view` |
| Escola reativada | `email-escola-reativada-1440.png` | novo · `admin_school_toggle_view` |
| Escola removida | `email-escola-removida-1440.png` | novo · `admin_school_delete_view` |
| Novo cadastro de escola | `email-novo-cadastro-1440.png` | existente · `register_view` |
| Escola aprovada | `email-escola-aprovada-1440.png` | existente · `admin_school_approve_view` |
| Escola recusada | `email-escola-recusada-1440.png` | existente · `admin_school_reject_view` |
| Nova devolutiva | `email-nova-devolutiva-1440.png` | existente · `feedback_start_view` |
| Resposta de devolutiva | `email-resposta-devolutiva-1440.png` | existente · `feedback_detail_view` |
| Novo aviso | `email-novo-aviso-1440.png` | existente · `announcement_create` |
| Lembrete de avaliação aberta | `email-lembrete-avaliacao-aberta-1440.png` | existente · `send_trilha_reminders` |
| Lembrete de avaliação encerrando | `email-lembrete-avaliacao-encerrando-1440.png` | existente · `send_trilha_reminders` |
| Lembrete de ciclo para a coordenação | `email-lembrete-ciclo-coordenacao-1440.png` | existente · `send_trilha_reminders` |
| Lembrete de devolutiva parada | `email-lembrete-devolutiva-1440.png` | existente · `send_trilha_reminders` |
| Lembrete de moderação pendente | `email-lembrete-moderacao-1440.png` | existente · `send_trilha_reminders` |
| Lembrete de avaliação da coordenação | `email-lembrete-avaliacao-coordenacao-1440.png` | existente · `send_trilha_reminders` |
| Convite de acesso | `email-convite-1440.png` | existente · `send_invitation_email` |
| Redefinição de senha | `email-redefinicao-senha-1440.png` | existente · `SafePasswordResetView` |
| Confirmação de email da escola | `email-confirmacao-email-escola-1440.png` | existente · `admin_school_approve_view` |

## Exportação para o Miro (`capturas/miro`)

`TRILHA-telas-completas-miro.pdf` tem 98 páginas (capa + 97 cartões) e é o
arquivo recomendado para subir no board; `pacotes/*.zip` trazem os mesmos
cartões em PNG numerado, para arrastar em blocos. O passo a passo, os limites
do Miro e a previsão de layout estão em `capturas/miro/COMO-IMPORTAR.md`, e o
índice página a página está em `capturas/miro/indice-miro.json`.
