# Emails da TRILHA

Todos os avisos saem pelo `accounts.email_notifications.send_once`, que monta o
email a partir de `templates/accounts/email_notification.html` (versão HTML) e
`email_notification.txt` (versão texto). Cada chamada declara um `kind`, o
destinatário e o evento (`target_type` + `target_id`); a tabela
`comunicacao_entregas_email` guarda uma linha por pessoa e evento, com status
`pending`, `sent` ou `failed`. Isso garante três coisas: ninguém recebe o mesmo
aviso duas vezes, uma falha fica registrada para nova tentativa e o log
`email_delivery type=... result=...` não expõe conteúdo nem endereço.

O envio nunca é em massa por decisão de projeto: o plano gratuito do Brevo tem
limite diário, então cada ação avisa apenas quem precisa saber. Avisos e
lembretes também são disparados por evento e por pessoa, nunca por lista
inteira.

## Avisos transacionais

| `kind` | Quando é enviado | Para quem |
| --- | --- | --- |
| `admin_school_registration` | Uma escola conclui o cadastro público | Administradores |
| `school_approved` | A administração aprova o cadastro | Coordenação criadora (link de confirmação de email) |
| `school_rejected` | A administração recusa o cadastro | Coordenação criadora |
| `invitation_accepted` | Alguém ativa um convite | Quem convidou |
| `student_enrolled` | Um aluno já cadastrado entra numa turma | Aluno |
| `password_changed` | A pessoa troca a própria senha | A própria pessoa |
| `email_changed` | A administração altera o email de acesso | A própria pessoa |
| `temporary_credential` | A coordenação gera uma credencial provisória | Professor ou aluno (sem a senha provisória no texto) |
| `access_disabled` | A coordenação desativa um acesso | A pessoa desativada |
| `access_reactivated` | A coordenação reativa um acesso | A pessoa reativada |
| `school_deactivated` | A administração pausa uma escola | Coordenação da escola |
| `school_reactivated` | A administração reativa uma escola | Coordenação da escola |
| `school_removed` | A administração remove uma escola | Coordenação da escola |
| `cycle_activated` | A coordenação publica um ciclo | Professores com avaliações no ciclo |
| `results_released` | A avaliação atinge o mínimo de cinco respostas | Professor da avaliação |
| `comment_published` | A coordenação aprova um comentário anônimo | Professor da avaliação |
| `feedback_new` | A coordenação abre uma devolutiva | Professor |
| `feedback_reply` | Chega uma nova mensagem na devolutiva | A outra parte da conversa |
| `announcement_new` | Um aviso é publicado | Alunos alcançados pelo aviso |

## Lembretes sob demanda

Enviados somente quando a coordenação aciona **Enviar lembretes agora** na tela
**Lembretes**. Não há envio automático nem cron. O sistema seleciona os avisos
pertinentes naquele momento e registra cada entrega com `send_once` para evitar
duplicidades.

| `kind` | Quando é enviado | Para quem |
| --- | --- | --- |
| `evaluation_opened` | Ciclo publicado iniciado há até três dias | Alunos que ainda não participaram |
| `evaluation_closing` | Ciclo publicado termina em até três dias | Alunos que ainda não participaram |
| `evaluation_closing_coordinator` | Ciclo publicado termina em até três dias | Coordenação |
| `feedback_reply_reminder` | Devolutiva parada há sete dias | Professor |
| `moderation_pending` | Há comentário pendente de moderação | Coordenação |
| `coordinator_rating_available` | A janela de 90 dias libera a avaliação da coordenação | Aluno |

## Templates próprios

| Email | Template | Origem |
| --- | --- | --- |
| Convite de acesso | `accounts/invitation_email.html` / `.txt` | `utils.send_invitation_email` |
| Redefinição de senha | `registration/password_reset_email.html` / `.txt` | `SafePasswordResetView` |
| Confirmação de email da escola | `accounts/email_confirmation.html` / `.txt` | Aprovação de cadastro |
| Resultado da confirmação | `accounts/email_confirmation_result.html` | Link de confirmação |

## Regras de segurança e privacidade

- Nenhum email leva notas, respostas, comentários ou nomes de estudantes.
- Senha provisória nunca é enviada por email: a coordenação mostra a senha uma
  única vez na tela e o email só orienta a troca.
- Avisos de segurança (`password_changed`, `email_changed`,
  `temporary_credential`, `access_disabled`, `access_reactivated`) usam o
  cabeçalho `X-Trilha-Email-Type: security`, que também aparece no log.
- Emails são enviados apenas para pessoas ativas e com email confirmado; as
  exceções (cadastro pendente, escola recusada, acesso desativado, escola
  removida) estão declaradas na própria chamada com `allow_inactive`,
  `require_school=False` ou `force=True`.
- Em desenvolvimento e demonstração o backend é o do console
  (`EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`); em testes,
  `locmem`. Nenhum email sai da máquina.

## Capturas

As versões renderizadas de todos esses emails estão em `capturas/emails/`
(desktop e celular) e nos cartões do board do Miro
(`capturas/miro/COMO-IMPORTAR.md`).
