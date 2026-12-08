# Emails

Todos os avisos transacionais saem por `accounts.email_notifications.send_once`, que monta a mensagem a partir de `templates/accounts/email_notification.html` (HTML) e `email_notification.txt` (texto puro).

## 1. Como o envio funciona

Cada chamada declara o `kind`, o destinatário e o evento (`target_type` + `target_id`). Antes de enviar, a função confere se a pessoa pode receber: conta ativa, email confirmado e escola ativa, salvo nas exceções declaradas na própria chamada.

A tabela `comunicacao_entregas_email` (`EmailDelivery`) guarda uma linha por pessoa e evento, com os estados `pending`, `sent` e `failed`, além da data da última tentativa e da mensagem técnica de erro. Isso garante três comportamentos:

- ninguém recebe o mesmo aviso duas vezes;
- uma falha fica registrada e pode ser tentada novamente;
- o log `email_delivery type=... result=...` não expõe conteúdo nem endereço.

O envio é sempre por evento e por pessoa, nunca em massa.

## 2. Avisos transacionais

| `kind` | Quando é enviado | Para quem |
| --- | --- | --- |
| `admin_school_registration` | Uma escola conclui o cadastro público | Administradores |
| `school_approved` | A administração aprova o cadastro | Coordenação criadora (link de confirmação de email) |
| `school_rejected` | A administração recusa o cadastro | Coordenação criadora |
| `invitation_accepted` | Alguém ativa um convite | Quem convidou |
| `student_enrolled` | Um aluno já cadastrado entra numa turma | Aluno |
| `password_changed` | A pessoa troca a própria senha | A própria pessoa |
| `email_changed` | A administração ou a coordenação criadora altera o próprio email de acesso | A própria pessoa |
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

## 3. Templates próprios

| Email | Template | Origem |
| --- | --- | --- |
| Convite de acesso | `accounts/invitation_email.html` / `.txt` | `accounts/utils.py` |
| Redefinição de senha | `registration/password_reset_email.html` / `.txt` | `SafePasswordResetView` |
| Confirmação de email da escola | `accounts/email_confirmation.html` / `.txt` | Aprovação de cadastro |
| Resultado da confirmação | `accounts/email_confirmation_result.html` | Link de confirmação |

## 4. Backend

Em produção, o backend é `accounts.email_backend.BrevoEmailBackend`, que chama a API do Brevo com a chave em `BREVO_API_KEY`. A configuração de produção recusa qualquer outro backend no carregamento, e o teste automatizado cobre essa regra.

Em desenvolvimento, use `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` para imprimir as mensagens no terminal; nos testes, o backend é `locmem`, e nenhum email sai da máquina.

## 5. Regras de segurança e privacidade

- Nenhum email leva notas, respostas, comentários ou nomes de estudantes.
- Senha provisória nunca é enviada por email: a coordenação mostra a senha uma única vez na tela e o email só orienta a troca.
- Avisos de segurança (`password_changed`, `email_changed`, `temporary_credential`, `access_disabled`, `access_reactivated`) usam o cabeçalho `X-Trilha-Email-Type: security`, que também aparece no log.
- Emails são enviados apenas para pessoas ativas e com email confirmado; as exceções (cadastro pendente, escola recusada, acesso desativado, escola removida) estão declaradas na própria chamada com `allow_inactive`, `require_school=False` ou `force=True`.
- Links usam `PUBLIC_BASE_URL` e caminhos assinados com validade de três dias.

## 6. Acompanhamento

A saúde do envio é observada pela tabela de entregas: linhas com estado `failed` indicam o tipo de aviso e o erro técnico, sem conteúdo da mensagem. O plano do Brevo tem limite diário, por isso o sistema evita envio em massa.
