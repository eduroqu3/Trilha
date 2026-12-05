# Guia de produto — TRILHA

## O que é

O TRILHA é uma plataforma web de escuta pedagógica. Estudantes avaliam professores e a coordenação; professores e coordenação consultam informações agregadas adequadas ao seu papel, para apoiar conversas sobre aprendizagem sem transformar os dados em ranking ou veredito.

O produto está em desenvolvimento ativo. O código cobre os principais fluxos de gestão escolar, avaliação anônima, comunicação e relatórios, e a interface interna foi reformulada em 05/12/2026.

## Estado atual (05/12/2026)

- 78 testes automatizados aprovados e `manage.py check` sem apontamentos.
- Área interna com identidade em creme, branco, verde profundo e dourado; listas com busca, ordenação e paginação; badges padronizadas; foco visível e navegação por teclado.
- Web service publicado no Render em `https://trilhaatual.onrender.com`, com deploy automático a partir da branch `master`.
- Banco Supabase Trilha de testes, repopulável pelo seed sintético; RLS habilitado nas tabelas públicas.
- Envio transacional pela API do Brevo, com registro de entregas por email.

## Perfis e permissões

| Perfil | Pode | Não pode |
| --- | --- | --- |
| **Aluno** | Responder às avaliações das próprias matrículas, consultar indicadores liberados, ler avisos destinados a si e editar dados permitidos da conta | Alterar papel, turma, matrícula ou notas; ver identidades de colegas |
| **Professor** | Consultar resultados agregados próprios, acompanhar devolutivas e incluir alunos nas turmas sob sua responsabilidade | Ver respostas individuais, quem respondeu ou resultados identificados de colegas; alterar permissões |
| **Coordenação** | Administrar a escola, usuários, estrutura, ciclos, questionários, lembretes, moderação, devolutivas, avisos e resultados institucionais | Associar respostas anônimas a alunos ou alterar a própria função |
| **Administrador** | Moderar cadastros, abrir escolas, ativar/desativar/remover acessos, consultar notas agregadas e usar o modo demonstrativo | Ser substituído por outro perfil nas telas administrativas |

O acesso cruzado a dados de outra escola retorna 404 ou ausência de dados.

## Fluxos principais

### Cadastro e aprovação de escola

O cadastro público cria a escola como pendente e inativa, com a coordenação criadora sem email confirmado. A administração aprova ou recusa o cadastro em **Cadastros**. Na aprovação, a escola é ativada e a coordenação recebe um link assinado, válido por três dias, para confirmar o endereço; o primeiro login só é liberado depois da confirmação. O link só é aceito uma vez e o reenvio fica disponível no detalhe da escola. A recusa mantém o registro para auditoria.

### Ciclos, questionários e avaliações

A coordenação cria um ciclo com datas, seleciona as perguntas do catálogo e define os vínculos participantes em um assistente de quatro etapas (dados, questionário, participantes e revisão). O ciclo pode ficar em rascunho, ser agendado ou publicado; a lista de ciclos mostra o status e o próximo passo.

O questionário docente tem cinco perguntas — clareza, organização, apoio à aprendizagem, comunicação e avaliação geral — em escala de 1 a 5, com “Não se aplica” e comentário opcional. Cada aluno responde uma vez por avaliação (professor + disciplina + turma + ciclo). A avaliação da coordenação é uma nota de 1 a 5, sem texto, com nova participação após 90 dias.

### Resultados, limiar e anonimato

Resultados, perguntas, comentários, filtros, comparações e exportações só aparecem com no mínimo **cinco respostas**. Abaixo disso, o dado é ocultado e explicado. A média da escola usa a pergunta geral das avaliações docentes liberadas no ciclo; não é nota oficial nem avaliação individual.

Respostas, comentários e participações não têm vínculo relacional entre si. O anonimato não é absoluto: contexto, respostas singulares ou texto livre ainda permitem inferência, por isso comentários passam por moderação. Não há ranking, lista de participantes ou comparação entre escolas; comparações entre ciclos exigem questionário, escala e contexto equivalentes.

### Comunicação

- **Devolutivas:** conversa privada entre coordenação e professor.
- **Avisos:** para todos os alunos, turmas ou alunos selecionados, com registro de leitura.
- **Lembretes:** configuráveis por escola (dias antes e horário), cobrindo abertura/encerramento de avaliações, devolutivas pendentes, moderação e avaliação da coordenação.
- **Emails:** complementam a comunicação interna e nunca devem conter notas, comentários privados ou dados sensíveis. Cada envio é registrado para auditoria.

### Administração e modo demonstrativo

O administrador vê painel, escolas, cadastros e uma seleção global de contas. O modo demonstrativo faz login real na conta escolhida para apresentações, com uma faixa fixa indicando o modo; “Encerrar modo” volta à conta administrativa. Contas sem acesso ativo aparecem na lista, mas não podem ser abertas.

## Regras de produto

- O ciclo é a unidade de contexto de toda avaliação e resultado.
- Dados insuficientes nunca são exibidos como se fossem conclusão.
- Nenhuma tela deve permitir identificar quem respondeu ou quem deixou de responder.
- Ações destrutivas pedem confirmação e preservam histórico quando há respostas.
- A interface deve funcionar sem recarregar a página para refletir alterações: ações enviam o formulário, o servidor redireciona e a tela já mostra o estado atualizado.
- Textos visíveis usam “ciclo”, “vínculo”, “pergunta” e “resposta” no singular/plural correto.

## Limitações e próximos passos

- **Estados vazios:** listas já explicam a ausência de resultados, mas cards de métricas e painéis ainda não têm um padrão único para escolas sem ciclos ou pessoas.
- **Comparações institucionais:** comparação entre escolas, redes ou recortes geográficos está fora do escopo até validação com escolas reais e revisão de privacidade.
- **Cron no Render:** o serviço `trilha-lembretes` está declarado no `render.yaml`, mas ainda precisa ser criado na conta Render para executar diariamente.
- **Email real:** o envio pelo Brevo depende de remetente verificado e acompanhamento de entregas; falhas mantêm o acesso bloqueado quando a confirmação é obrigatória.
- **Cold start:** no plano free do Render, a primeira visita após inatividade pode levar alguns segundos.
- **Acessibilidade:** a última auditoria não encontrou controles sem nome, inputs sem rótulo ou problemas de foco; novas telas devem repetir a checagem.

## Acesso de demonstração

As credenciais do seed sintético estão no [Guia técnico](GUIA_TECNICO.md). Use apenas dados de teste; o Supabase Trilha não deve receber dados pessoais reais.

## Créditos de imagem

A foto da seção “A proposta” é de Vitaly Gariev (`@silverkblack`) na Unsplash, imagem `TB5HpfJf7mA`, salva localmente em `static/img/proposta-estudantes-vitaly-gariev.jpg`, com atribuição visível na landing.
