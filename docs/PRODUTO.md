# Planejamento do sistema TRILHA

## 1. Objetivo e princípios

O TRILHA será um sistema interno para alunos avaliarem professores e a coordenação, e para cada público consultar informações úteis à sua função. A coordenação acompanhará tendências e pontos de atenção; cada professor verá seus próprios resultados; os alunos poderão consultar indicadores gerais da escola.

O produto deve ser simples de usar, anônimo na apresentação dos resultados, fiel às respostas registradas e orientado a decisões. O visual deve servir à compreensão e à tarefa. O JavaScript deve melhorar a agilidade, sem se tornar mais importante que o funcionamento ou impedir o uso das funções essenciais.

Este documento descreve o produto planejado; não significa que todas as funções aqui descritas já estejam implementadas.

## 2. Perfis e permissões

- **Aluno:** responde às avaliações disponíveis de seus professores, avalia a coordenação dentro do intervalo permitido, consulta os indicadores gerais da escola, vê avisos destinados a si e edita os dados permitidos da própria conta.
- **Professor:** consulta resultados agregados das próprias turmas e disciplinas, acompanha e responde devolutivas, pode cadastrar ou convidar alunos somente para turmas sob sua responsabilidade, consulta a nota agregada da coordenação quando liberada e edita os dados permitidos da própria conta.
- **Coordenação:** administra usuários, turmas e disciplinas; organiza períodos e questionários; modera comentários; consulta métricas institucionais; envia devolutivas e avisos; gera relatórios e edita os dados permitidos da própria conta.

Cada perfil acessa apenas os dados e ações necessários à sua função. Professores não gerenciam outros professores ou a coordenação, nem cadastram alunos fora de suas turmas. A coordenação não pode associar respostas anônimas a alunos.

## 3. Avaliação de professores

A coordenação abre períodos de avaliação com datas de início e fim e seleciona as turmas, disciplinas e professores participantes. Cada formulário corresponde a uma combinação de professor, disciplina, turma e período, para que resultados de contextos diferentes não sejam misturados.

O aluno vê somente as avaliações relacionadas às suas matrículas e responde uma vez a cada avaliação. O questionário é curto, comum entre professores para permitir comparações e usa escala de **1 a 5**, com “Não se aplica” quando necessário. As perguntas podem abordar clareza das explicações, organização, estímulo à aprendizagem, comunicação e avaliação geral. O comentário é opcional.

Após responder, o aluno recebe confirmação. A confirmação de participação não deve ser vinculada ao conteúdo das respostas para professores ou coordenação. Comentários passam pela revisão da coordenação antes de serem exibidos; ela pode aprová-los ou ocultá-los por identificação pessoal, ofensa ou conteúdo impróprio, sem ver a identidade do autor.

## 4. Avaliação contínua da coordenação

A área do aluno mantém sempre visível a opção **Avaliar a coordenação**. O aluno escolhe uma nota de **1 a 5**, sem campo de texto. Após avaliar, poderá responder novamente depois de **90 dias**. A opção continua acessível durante todo o período, indicando quando a próxima avaliação estará disponível.

A nota não fica associada à identidade do aluno. Um registro separado controla a data a partir da qual esse aluno pode avaliar novamente, sem ligação com a nota enviada. A coordenação e os professores podem consultar apenas resultados agregados, depois de atingido o limiar mínimo.

A nota corrente considera as respostas dos **últimos 12 meses**. A tela deve informar o intervalo considerado e o número de respostas. A evolução pode ser mostrada em períodos maiores somente quando cada recorte alcançar o limiar de divulgação.

## 5. Anonimato e divulgação de resultados

O limiar inicial é de **cinco respostas**. Aplica-se a dashboards, filtros, comparações, comentários apresentados e relatórios. Se o recorte não atingir cinco respostas, o sistema informa que ainda não há respostas suficientes e não mostra o resultado.

Nas avaliações de professores, o limiar deve ser respeitado para cada combinação de professor, disciplina, turma e período. Na avaliação contínua da coordenação, aplica-se ao conjunto de respostas dos últimos 12 meses e a cada recorte comparativo.

Separar o controle de participação do conteúdo das respostas é obrigatório, assim como evitar identificadores compartilhados que permitam religá-los. Resultados individuais, nomes de participantes, respostas em nível de aluno e listas de quem ainda não respondeu nunca aparecem para professores. O limiar reduz o risco de identificação, mas não elimina inferências possíveis por contexto; o sistema não deve prometer anonimato absoluto. Comentários livres podem conter pistas identificadoras e, por isso, exigem moderação.

## 6. Dashboards por perfil

### Coordenação

O dashboard da coordenação prioriza decisões institucionais: participação agregada; médias e distribuição das respostas por pergunta, professor, disciplina, turma e período; evolução entre períodos comparáveis; pontos fortes; e aspectos que merecem atenção. Comentários aprovados, moderação pendente, devolutivas e avisos também devem ser acessíveis a partir de áreas próprias.

Uma observação como “a média caiu em relação ao período anterior” ou “a pergunta sobre clareza ficou abaixo do parâmetro definido” deve informar o período, a pergunta e a quantidade de respostas considerada. Não haverá ranking automático como conclusão principal. Comparações devem explicitar diferenças de contexto e só aparecer quando os recortes forem válidos e alcançarem o limiar.

### Professor

O professor vê somente os próprios resultados: notas e distribuições por pergunta, turma e disciplina; evolução entre períodos; quantidade de respostas considerada; comentários aprovados quando disponíveis; e, se houver volume suficiente, uma referência geral da escola. Não acessa respostas individuais nem resultados identificados de outros professores.

### Aluno

A área do aluno pode apresentar a nota geral da escola e a nota agregada da coordenação, respeitando o limiar, e mostrar o período e o número de respostas de cada indicador. A nota geral da escola é a média da pergunta geral das avaliações de professores no período selecionado, considerando apenas avaliações liberadas pelo limiar. É um indicador institucional agregado, não uma nota oficial nem uma avaliação individual de cada professor.

### Regras de qualidade das métricas

Cada métrica deve indicar o que mede, o período coberto e a quantidade de respostas. Sempre que útil, médias vêm acompanhadas da distribuição das notas. Comparações usam perguntas, escalas e períodos equivalentes. Os resultados são calculados a partir das respostas válidas; agregados não devem ser inventados ou mantidos em desacordo com os dados de origem. Quando os dados forem insuficientes, a tela explica a limitação em vez de sugerir uma conclusão.

## 7. Gestão de usuários e acesso

A coordenação gerencia usuários, papéis, turmas e vínculos. Professores podem incluir ou convidar alunos somente para as turmas que lecionam; a coordenação mantém supervisão, pode corrigir cadastros e resolve duplicidades.

Convites continuam disponíveis. Para recuperação quando o aluno ou professor não consegue usar a redefinição por email, a coordenação pode gerar uma credencial provisória. Ela é exibida uma única vez, a anterior é invalidada ao gerar outra, e o usuário precisa definir uma senha própria no primeiro acesso. A coordenação acompanha o estado da conta, mas não consegue consultar uma credencial já exibida nem a senha definida pelo usuário.

As telas de conta permitem editar apenas dados pessoais autorizados. Alunos não alteram papel, matrícula ou turma; professores não alteram papel, turmas, disciplinas ou permissões; a coordenação não altera a própria função por essa tela. As alterações administrativas de outras contas ficam em uma área separada.

## 8. Devolutivas pedagógicas

A coordenação pode enviar uma devolutiva a um professor, e o professor pode responder. Ambos têm um painel com as devolutivas a que têm acesso, o conteúdo, as datas e o estado — por exemplo, enviada, aguardando resposta ou respondida. A conversa é restrita à coordenação e ao professor destinatário. Referências a avaliações devem usar somente dados agregados, nunca revelar alunos ou respostas identificáveis.

## 9. Avisos

A coordenação pode publicar um aviso para todos os alunos, para uma ou mais turmas ou para alunos selecionados manualmente. Os destinatários consultam os avisos em uma área própria. A coordenação pode acompanhar a publicação e, se habilitado, a visualização. Os avisos não alteram as regras de avaliação ou anonimato.

## 10. Lembretes por email

Email complementa as notificações internas e não é o único local onde tarefas e avisos ficam acessíveis. As mensagens devem ser breves, direcionar ao TRILHA e não incluir notas, comentários privados ou dados sensíveis.

- **Alunos:** aviso de abertura e lembrete antes do encerramento de uma avaliação de professor, somente enquanto estiver pendente; notificação de novo aviso destinado à turma ou ao aluno; lembrete da avaliação da coordenação quando voltar a estar disponível, sem pressão para responder.
- **Professores:** aviso de nova devolutiva e lembrete de resposta pendente ou prazo próximo.
- **Coordenação:** alertas sobre avaliações próximas do encerramento, moderação pendente ou devolutivas que aguardam acompanhamento.

Limitar lembretes repetidos da mesma tarefa. Notificações relevantes também devem permanecer disponíveis dentro do sistema.

## 11. Relatórios

Coordenação e professores podem exportar relatórios compatíveis com suas permissões. O **PDF** apresenta resumo e gráficos para leitura; o **CSV** contém tabelas agregadas para análise posterior. Ambos respeitam o limiar e as mesmas regras de escopo dos dashboards, sem incluir identidades de alunos ou linhas de respostas individuais. Comentários só podem ser incluídos se aprovados e sem dados pessoais.

## 12. Desempenho e experiência de uso

Priorizar páginas leves, consultas sem redundância e carregamento apenas dos dados necessários à tela ou filtro ativo. As métricas devem ser calculadas sem baixar todas as respostas ao navegador. O JavaScript melhora interações e rapidez, mas as funções essenciais precisam continuar claras e utilizáveis sem efeitos visuais complexos.

A interface privilegia tarefas, leitura dos dados e tomada de decisão: nomes claros, filtros fáceis, gráficos legíveis, períodos identificados e explicação explícita quando um resultado está oculto pelo limiar ou ainda não existe. Funcionalidade e clareza têm prioridade sobre animações e decoração.

## 13. Escopo inicial

A primeira versão deve incluir perfis e permissões; gestão de usuários e inclusão restrita de alunos por professores; períodos e questionários de professores; avaliação contínua da coordenação; anonimato e limiar de cinco respostas; dashboards distintos para coordenação, professores e alunos; moderação de comentários; devolutivas e respostas; avisos; área de conta; credenciais provisórias de uso único; lembretes por email; e relatórios PDF e CSV.

Não fazem parte do início rankings automáticos, análises preditivas, questionários inteiramente diferentes por professor ou funcionalidades complexas sem necessidade comprovada. As métricas devem ser úteis e explicáveis antes de serem sofisticadas.

## 14. Parâmetros base adotados

- Limiar de divulgação: **cinco respostas**.
- Intervalo para nova avaliação da coordenação pelo mesmo aluno: **90 dias**.
- Período-base da nota contínua da coordenação: **últimos 12 meses**.
- Escala de avaliações: **1 a 5**.
