# Privacidade e anonimato

Este documento explica, em linguagem simples, como o TRILHA protege quem responde, o que a escola consegue ver e quais limites o anonimato tem. Ele é destinado a estudantes, professores, coordenação e equipe administrativa. O desenho das tabelas está em [Modelo de dados](../tecnico/modelo-de-dados.md).

## 1. O que o TRILHA registra

O sistema separa dois tipos de informação:

| Informação | Exemplo | Quem vê |
| --- | --- | --- |
| **Participação** | “Este aluno respondeu ao ciclo de novembro” | A escola, apenas como número |
| **Resposta** | Nota 4 na pergunta sobre clareza; comentário sobre a aula | Professor e coordenação, somente em conjunto |

A participação existe para impedir respostas duplicadas e para calcular quantos estudantes já participaram. A resposta existe para produzir o retrato do conjunto. As duas informações **não têm vínculo relacional entre si**: o banco não guarda “o aluno X deu nota 4”.

Também são registrados dados de conta (nome, email, papel, turma), configurações da escola, ciclos, perguntas, vínculos docentes, comentários moderados, avisos, leituras e entregas de email.

## 2. O limiar de cinco respostas

Nenhum indicador é exibido com menos de **cinco respostas**. O limiar vale para médias, distribuição por pergunta, filtros, comparações, comentários e exportações.

Por que cinco: com uma ou duas respostas, qualquer leitura do conjunto se confunde com a opinião de uma pessoa específica. O limiar reduz esse risco, mas não o elimina em turmas muito pequenas — por isso ele é combinado com as outras proteções.

Abaixo do limiar, a tela não mostra “zero” nem uma média parcial: mostra uma explicação de que o dado está protegido.

## 3. O que cada perfil vê

| Perfil | Vê | Não vê |
| --- | --- | --- |
| **Aluno** | Suas avaliações, avisos e indicadores liberados | Respostas de colegas, identidade de quem respondeu |
| **Professor** | Seus resultados agregados, comentários aprovados e devolutivas | Respostas individuais, quem respondeu, resultados de colegas |
| **Coordenação** | Resultados da escola, moderação, devolutivas e avisos | Vínculo entre aluno e resposta |
| **Administrador** | Escolas, contas e números gerais da plataforma | Respostas de estudantes |

O acesso cruzado a dados de outra escola retorna erro ou ausência de dados.

## 4. Comentários e moderação

O comentário é opcional e limitado a **1.200 caracteres**. Todo texto passa por moderação antes de chegar ao professor:

- **pendente** — aguardando análise;
- **aprovado** — visível para o professor;
- **oculto** — retirado da leitura pedagógica, mas preservado para auditoria.

A moderação existe porque o texto livre é o ponto mais frágil do anonimato: mesmo sem nome, um comentário pode descrever uma situação única e permitir inferência. A coordenação deve ocultar textos com nomes, detalhes pessoais ou acusações que não contribuam para a melhoria da aula.

## 5. Limites do anonimato

O TRILHA protege a identidade por desenho, mas não promete anonimato absoluto. Situações de risco:

- **turmas muito pequenas**, em que o conjunto se confunde com poucas pessoas;
- **respostas extremas e isoladas**, que se destacam no grupo;
- **comentários com detalhes únicos** — um episódio, um horário, um trabalho específico;
- **combinação de recortes** — filtrar por turma, disciplina e período até chegar a um grupo mínimo;
- **contexto externo** — o professor pode saber quem faltou ou quem reclamou publicamente.

Recomendações práticas:

- não responda identificando-se nem citando colegas;
- descreva a prática, não a pessoa;
- evite combinar filtros até isolar um grupo pequeno;
- trate resultados como sinal coletivo, não como prova sobre alguém.

## 6. Proteções técnicas

- O banco de dados é acessado **apenas pelo backend**; o navegador nunca recebe credenciais do banco.
- O RLS está habilitado em todas as 34 tabelas do schema público, sem políticas para acesso anônimo: mesmo com uma chave exposta, o acesso direto pelo navegador permanece bloqueado.
- Cada requisição é autorizada pelo papel do usuário e pela escola à qual ele pertence.
- Senhas são gravadas com Argon2id dentro dos parâmetros recomendados pela OWASP em todos os ambientes; hashes antigos de PBKDF2-SHA256 são regravados no próximo acesso.
- Convites e links de confirmação são assinados e expiram em três dias.
- Cookies seguros, proteção CSRF e HTTPS são obrigatórios em produção.
- Ações administrativas e trocas de sessão são registradas em log de auditoria.
- Emails transacionais não carregam notas, comentários privados ou dados sensíveis.

## 7. O que evitar

- Digitar dados de estudantes reais em ambientes de demonstração.
- Exportar relatórios e compartilhá-los fora dos canais da escola.
- Publicar capturas de tela com nomes, emails ou turmas identificáveis.
- Usar o modo demonstrativo para navegar em dados reais durante apresentações.
- Manter contas antigas ativas sem necessidade.

## 8. Responsabilidades

A escola define as finalidades da escuta, o período, as perguntas e o público; a equipe que opera o TRILHA mantém a infraestrutura e as proteções técnicas. Antes de usar o sistema com dados reais, a escola deve revisar sua política de privacidade, informar estudantes e responsáveis e definir quem acessa o quê.

Este documento descreve o comportamento do produto e não substitui orientação jurídica. O uso com dados reais deve seguir a política de privacidade da instituição que opera a plataforma.

## 9. Perguntas rápidas

**O professor sabe quem respondeu?** Não. Ele vê apenas o conjunto, a partir de cinco respostas.

**A coordenação consegue ligar um comentário a um aluno?** Não pela plataforma. O comentário não tem vínculo com a participação.

**Por que meu comentário não apareceu?** Ele pode estar pendente de moderação ou ter sido ocultado.

**Meus dados são vendidos ou compartilhados?** Não. O sistema não tem publicidade nem compartilhamento com terceiros; os dados ficam no banco da TRILHA e são usados para a escuta da escola.

**Posso pedir a exclusão dos meus dados?** A escola é a responsável pelo cadastro. Procure a coordenação para solicitar correção ou exclusão; a plataforma preserva apenas o que for necessário para auditoria.
