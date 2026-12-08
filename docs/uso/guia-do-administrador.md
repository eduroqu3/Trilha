# Guia do administrador

Este guia descreve a área administrativa do TRILHA: a análise de cadastros de escolas, a gestão de acessos e o modo demonstrativo. Ele é destinado à equipe que opera a plataforma, não à coordenação das escolas.

## 1. Entrar e reconhecer o menu

O administrador acessa com a conta administrativa da equipe. O menu tem um único grupo, **Administração**, com cinco telas:

- **Painel** — escolas ativas, ciclos registrados, cadastros pendentes e últimas movimentações;
- **Escolas** — lista das escolas aprovadas e acesso ao detalhe de cada uma;
- **Modo demonstrativo** — seleção de contas para apresentações;
- **Cadastros** — pedidos de abertura de escola aguardando análise;
- **Apresentação** — painel com QR Code para escuta coletiva em eventos.

## 2. Analisar cadastros

Em **Cadastros**, cada pedido mostra o nome da escola, a pessoa responsável, o email e a data do pedido. Use a busca para localizar um registro e os botões **Aprovar** ou **Recusar** para abrir a confirmação.

### Aprovar

A aprovação faz três coisas ao mesmo tempo:

1. ativa a escola;
2. libera a coordenação criadora como contato principal;
3. envia um **link assinado, válido por três dias**, para a coordenação confirmar o email.

O primeiro login continua bloqueado até a confirmação. Se o link expirar, abra o detalhe da escola e use **Reenviar confirmação**.

### Recusar

A recusa mantém o registro para auditoria e não cria acesso. Registre o motivo antes de recusar; se o pedido for legítimo, peça a correção dos dados e aguarde um novo cadastro.

## 3. Gerenciar escolas

Em **Escolas**, a lista mostra situação, contatos e data de aprovação. O detalhe reúne:

- dados da escola e da coordenação;
- números de turmas, pessoas e ciclos;
- ações de manutenção.

### Ativar e desativar

**Desativar escola** bloqueia o login de todas as contas daquela escola, preservando os dados. **Ativar escola** devolve o acesso. Use a desativação para encerramento de parceria ou suspeita de uso indevido, sempre com registro do motivo.

### Remover escola

**Remover escola** encerra todos os acessos e preserva o histórico para auditoria. A confirmação pede o nome da escola; leia com atenção antes de concluir. Não há como desfazer pela interface.

## 4. Usar o modo demonstrativo

O modo demonstrativo existe para apresentações: permite entrar em uma conta real da escola sem pedir a senha ao usuário.

1. Abra **Modo demonstrativo** ou o botão **Modo demonstrativo** no detalhe da escola.
2. Filtre por escola e papel e clique em **Acessar**.
3. Uma faixa fixa indica que você está na conta da escola. As ações funcionam de verdade e **podem alterar dados**.
4. Para sair, clique em **Encerrar modo**. A conta administrativa é restaurada.

Cuidados:

- não use o modo durante um ciclo em andamento sem necessidade;
- evite criar, excluir ou alterar dados em uma escola real durante a apresentação;
- contas sem acesso ativo aparecem na lista, mas não podem ser abertas;
- a troca de sessão é registrada para auditoria.

## 5. Conduzir a apresentação pública

Em **Apresentação**, o administrador abre uma sessão com QR Code para que o público responda a uma pergunta única pelo celular.

1. Clique em **Abrir apresentação**. O sistema gera o QR Code e o endereço de participação.
2. Projete a tela para o público. Cada participante acessa o link, sem cadastro.
3. Acompanhe as respostas chegando em tempo real.
4. Use **Novo QR** para rotacionar o código e **Encerrar** ao final; **Limpar** apaga as respostas da sessão.

A apresentação é isolada da área escolar: ela usa uma escola própria de demonstração e não altera os ciclos das escolas reais.

## 6. Acompanhar a operação

O **Painel** administrativo dá a visão geral da plataforma: escolas ativas, ciclos registrados e cadastros pendentes. Ele não mostra respostas de estudantes nem resultados por escola.

Para acompanhar a saúde do serviço, a equipe técnica usa os registros de entrega de email e os logs da aplicação, descritos em [Emails](../tecnico/emails.md) e [Operação](../tecnico/operacao.md).

## 7. Boas práticas

- responda aos cadastros em até dois dias úteis;
- confirme os dados da escola por um canal independente antes de aprovar;
- registre o motivo de toda desativação ou remoção;
- não compartilhe a conta administrativa; cada pessoa deve ter a própria;
- ao terminar uma apresentação, saia do modo demonstrativo antes de fechar o navegador;
- nunca publique capturas com dados de escolas reais.

## 8. Perguntas rápidas

**Aprovar já libera o login da coordenação?** Não. A escola é ativada, mas o primeiro acesso depende da confirmação do email.

**O link de confirmação expirou. E agora?** Use **Reenviar confirmação** no detalhe da escola.

**Desativar apaga os dados?** Não. Apenas bloqueia o acesso; os dados permanecem.

**Remover escola pode ser desfeito?** Não pela interface. Os dados ficam preservados para auditoria, mas os acessos são encerrados.

**O modo demonstrativo é somente leitura?** Não. Ele faz login real na conta escolhida, e as ações podem alterar dados.

**O administrador vê respostas de alunos?** Não. A área administrativa trabalha com escolas e contas, não com respostas individuais.
