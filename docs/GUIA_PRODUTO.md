# Visão do produto — TRILHA

O TRILHA é uma plataforma web de escuta pedagógica. Ele organiza a avaliação anônima de professores e da coordenação por estudantes e transforma o conjunto das respostas em material para conversas sobre aprendizagem — sem ranking, sem veredito e sem exposição individual.

**Revisão:** 06/12/2026.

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

**Anonimato por desenho.** A participação registra que o aluno respondeu; as respostas não ficam ligadas a ela. Nenhuma tela oferece a lista de quem participou.

**Divulgação responsável.** O limiar de cinco respostas vale para médias, perguntas, comentários, filtros, comparações e exportações. Abaixo dele, o dado é ocultado com explicação.

**Conversa pedagógica.** O produto não produz nota oficial, ranking ou punição. Ele cria condições para que professor e coordenação conversem sobre o que funciona e o que pode mudar.

**Contexto antes de número.** Comparações só fazem sentido entre ciclos equivalentes e encerrados. Um número sem contexto é tratado como sinal, não como conclusão.

**Privacidade operacional.** O banco é acessado apenas pelo backend, o RLS está habilitado, os convites expiram e os emails não carregam notas ou comentários.

## 4. Quem usa

| Perfil | Papel no ciclo |
| --- | --- |
| **Aluno** | Responde às avaliações das próprias matrículas, lê avisos e acompanha indicadores liberados |
| **Professor** | Consulta resultados agregados, conversa por devolutivas e mantém os alunos das suas turmas |
| **Coordenação** | Organiza pessoas, estrutura, ciclos, o cadastro da escola, moderação, avisos e relatórios |
| **Administrador** | Analisa cadastros, ativa acessos e conduz demonstrações |

## 5. O que o TRILHA não é

- Não é um sistema de nota oficial ou de avaliação de desempenho.
- Não é uma rede social: não há feed, curtidas ou comentários públicos.
- Não é um painel de vigilância: a escola não vê quem respondeu nem o que cada aluno respondeu.
- Não é um produto multi-tenant aberto: cada escola tem seu espaço, e o acesso cruzado é bloqueado.

## 6. Estado atual

A versão publicada cobre cadastro e aprovação de escola, gestão de usuários e estrutura, ciclos com assistente de quatro etapas, avaliação docente e da coordenação, moderação, devolutivas, avisos, resultados com comparação e exportações. A interface foi reformulada em dezembro de 2026, com identidade em creme, verde e dourado, listas pesquisáveis e foco visível para navegação por teclado. Em dezembro de 2026, os resultados passaram a usar um painel analítico único com seis leituras (visão geral, perguntas, dimensões, matriz de calor, vínculos e comparação), filtros sem recarga e exportação em CSV, e a funcionalidade de lembretes foi removida.

A fotografia de 05/12/2026 registra 78 testes automatizados aprovados e verificação de configuração sem apontamentos. As capturas usam dados sintéticos.

## 7. Limites conhecidos

- **Email real:** o envio pelo Brevo depende de remetente verificado e acompanhamento das entregas.
- **Cold start:** o plano gratuito hiberna o serviço; a primeira visita após inatividade pode demorar.
- **Acessibilidade:** a última auditoria não encontrou ocorrências críticas, mas a validação com leitor de tela ainda precisa ser concluída.
- **Política de privacidade:** o texto institucional ainda será publicado; até lá, o uso com dados reais deve ficar restrito a pilotos acompanhados.
- **Comparações institucionais:** comparar escolas ou redes está fora do escopo até validação com escolas reais.

## 8. Próximos passos

1. Validar a entrega real de emails em produção.
2. Revisar os textos com uma escola parceira.
3. Concluir a auditoria de acessibilidade com NVDA.
4. Publicar a política de privacidade institucional.

## 9. Documentação relacionada

- [Guia do aluno](GUIA_DO_ALUNO.md)
- [Guia do professor](GUIA_DO_PROFESSOR.md)
- [Guia da coordenação](GUIA_DA_COORDENACAO.md)
- [Guia do administrador](GUIA_DO_ADMINISTRADOR.md)
- [Privacidade e anonimato](PRIVACIDADE_E_ANONIMATO.md)
- [Perguntas frequentes](PERGUNTAS_FREQUENTES.md)
- [DER da versão básica](DER_VersaoBasica.jpg) e [DER da versão completa](DER_VersaoCompleta.png)
- [Documentação técnica no Notion](https://app.notion.com/p/42c9a6467cfc81e88199f469377875d8)
