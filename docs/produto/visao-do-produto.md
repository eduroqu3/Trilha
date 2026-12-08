# Visão do produto

O TRILHA é uma plataforma web de escuta pedagógica. Ele organiza a avaliação anônima de professores e da coordenação por estudantes e transforma o conjunto das respostas em material para conversas sobre aprendizagem — sem ranking, sem veredito e sem exposição individual.

## 1. O problema

Escolas costumam coletar opiniões de estudantes de forma dispersa: um formulário solto, uma conversa de corredor, uma caixa de sugestões. O resultado raramente chega ao professor em condições de uso, e a exposição de quem respondeu é um risco constante. Ao mesmo tempo, a coordenação precisa de evidências para apoiar a prática docente sem transformar a escuta em vigilância.

## 2. A proposta

O TRILHA fecha o ciclo em quatro passos:

1. **Preparar** — a coordenação define período, perguntas e vínculos participantes.
2. **Responder** — o estudante avalia com escala de 1 a 5, “Não se aplica” e comentário opcional.
3. **Ler o conjunto** — resultados, comentários, filtros e exportações só aparecem a partir de cinco respostas.
4. **Conversar** — a coordenação modera comentários, registra devolutivas com cada professor e publica avisos.

O ciclo é a unidade de contexto: todas as avaliações e leituras acontecem dentro de um período com regras claras.

## 3. Princípios

**Anonimato por desenho.** A participação registra que o aluno respondeu; as respostas não ficam ligadas a ela. Nenhuma tela oferece a lista de quem participou. O desenho das tabelas está em [Modelo de dados](../tecnico/modelo-de-dados.md).

**Divulgação responsável.** O limiar de cinco respostas vale para médias, perguntas, comentários, filtros, comparações e exportações. Abaixo dele, o dado é ocultado com explicação.

**Conversa pedagógica.** O produto não produz nota oficial, ranking ou punição. Ele cria condições para que professor e coordenação conversem sobre o que funciona e o que pode mudar.

**Contexto antes de número.** Comparações só fazem sentido entre ciclos equivalentes e encerrados. Um número sem contexto é tratado como sinal, não como conclusão.

**Privacidade operacional.** O banco é acessado apenas pelo backend, o RLS está habilitado, os convites expiram e os emails não carregam notas ou comentários.

## 4. Quem usa

| Perfil | Papel no ciclo | Guia |
| --- | --- | --- |
| **Aluno** | Responde às avaliações das próprias matrículas, lê avisos e acompanha indicadores liberados | [Guia do aluno](../uso/guia-do-aluno.md) |
| **Professor** | Consulta resultados agregados, conversa por devolutivas e mantém os alunos das suas turmas | [Guia do professor](../uso/guia-do-professor.md) |
| **Coordenação** | Organiza pessoas, estrutura, ciclos, o cadastro da escola, moderação, avisos e relatórios | [Guia da coordenação](../uso/guia-da-coordenacao.md) |
| **Administrador** | Analisa cadastros, ativa acessos e conduz demonstrações | [Guia do administrador](../uso/guia-do-administrador.md) |

## 5. O que o TRILHA não é

- Não é um sistema de nota oficial ou de avaliação de desempenho.
- Não é uma rede social: não há feed, curtidas ou comentários públicos.
- Não é um painel de vigilância: a escola não vê quem respondeu nem o que cada aluno respondeu.
- Não é um produto multi-tenant aberto: cada escola tem seu espaço, e o acesso cruzado é bloqueado.
- Não compara escolas ou redes entre si.

## 6. Escopo coberto pela versão publicada

A aplicação cobre cadastro e aprovação de escola, gestão de usuários e estrutura, ciclos com assistente de quatro etapas, avaliação docente e da coordenação, moderação, devolutivas, avisos, resultados com comparação e exportações.

Os resultados ficam em um painel analítico único com seis leituras: visão geral, perguntas, dimensões, matriz de calor, vínculos e comparação. Os filtros atualizam o painel sem recarregar a página, e as tabelas têm busca, ordenação e exportação em CSV.

A interface usa identidade em creme, verde e dourado, listas pesquisáveis e foco visível para navegação por teclado, e responde a celular, tablet e computador.
