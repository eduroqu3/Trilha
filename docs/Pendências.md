
## 1. Reformular ecossistema Resultados e Relatórios 

Fazer uma reformulação e aprimoração TOTAL no ecossistema de visualização de resultados e métricas da aplicação.
Contexto: Ja tinha reformulado esse ecossistema, entretanto perdi as alterações, foi uma reformulação total desses ecossistema atual. Inclusive, foi aplicada a migration 0012 no supabase, que gerava índices para otimização de consultas, busque ela no supabase e recrie seu arquivo. Esse é o relatório do que havia sido implementado, siga-o para a reformulação nova:
- **Painel analítico único**, com seis leituras: visão geral, perguntas, dimensões, matriz de calor, vínculos e comparação entre ciclos.
- **Filtros AJAX** por ciclo, dimensão, professor, disciplina e turma, atualizando apenas o bloco de resultados, com histórico do navegador e chips de filtros ativos.
- **Gráficos SVG interativos** de tendência, distribuição, barras, dumbbell e anel de participação, com tooltip, foco por teclado e fallback textual.
- **Matriz de calor** por grupo e pergunta, com alternância entre média e percentual favorável.
- **Comparações mais completas**: ciclo anterior automático, até cinco ciclos equivalentes, variação por pergunta e por dimensão, além de comparação descritiva sem inferência de causalidade.
- **Busca, ordenação e exportação CSV** nas dimensões e nos vínculos; exportação do painel completo da coordenação e da visão do professor.
- **Privacidade preservada**: nenhum microdado enviado ao navegador; recortes com menos de cinco respostas ficam ocultos também nos CSVs e comentários.
- **Desempenho**: a visão da coordenação passou de cerca de 17 consultas para 12, com respostas locais em torno de 120–300 ms conforme o recorte e o cache; a visão do professor executa 11 consultas, em torno de 115 ms. A migração `0012_results_query_indexes` foi aplicada no Supabase.
- **Identidade visual TRILHA** mantida — verde profundo, creme, pálido, mostarda, Fraunces e Manrope — com layout responsivo para desktop e mobile.

## 2. Lembretes
Remover funcionalidade de lembretes do sistema, uma vez que ja existem os avisos e os lembretes automáticos não serão mais implementados. Garanta a remoção completa de tudo referente ao envio de lembretes e todos os seus links e referencias em outras páginas.

## 3. Coordenação
A conta de Coordenação que criou a escola, e exclusivamente ela, pode: 
- Alterar email da propria conta, assim como o admin
- Adicionar informações de endereço da escola, na área da escola

## 4. Lista de Moderação
Adicione um limite de altura para a pagina de moderação, a lista está muito longa, faça como no resto da aplicação e adicione um fluxo de navegação por paginamento.

## 5. Otimização do projeto
Otimize as consultas em todas as areas da aplicação. Crie migrations assim como a 0012 para aumentar a velocidade das buscas, adicione AJAX contundente em todo o projeto onde for aplicável e recomendado, visando sempre ganho de performance e corrijir problemas de recarga de página sempre que rodar uma ação básica, como na lista de moderação ao aprovar ou desaprovar um comentário.

## 6. Teste manual da aplicação hospedada
Após rodar a suíte de testes completa, faça commit das alterações e suba para uma nova branch: ProjetoFinal2 no repositório origin. Espere o auto-deploy no Render e então teste toda a aplicação simulando o fluxo dos usuários, testando todas as funcionalidades e acessando todas as páginas. Liste nesse mesmo arquivo docs\Pendências.md outras pendências encontradas e pontos de possivel melhoria. Após documentar as pendencias, resolva elas novamente, suba as alterações, faça o teste na aplicação hospedada e repita o ciclo até não achar nenhuma pendencia ou potencial ponto de melhoria.