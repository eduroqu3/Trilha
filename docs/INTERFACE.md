# Interface TRILHA

## Identidade e tokens

Use os PNGs existentes em `static/img/`; não distorça, recolora ou recrie a marca. A versão horizontal é padrão no cabeçalho/rodapé; use o símbolo isolado no favicon e em contextos compactos.

| Token | Cor | Uso |
|---|---|---|
| `--cream` | `#FAF6EE` | fundo principal e texto sobre verde |
| `--sand` | `#F0E9DA` | seções alternadas |
| `--deep` | `#216B58` | marca, destaque e CTA primário |
| `--dark` | `#243A31` | texto principal |
| `--pale` | `#DCE8D4` | cartões e realces |
| `--sage` | `#9DBBA1` | elementos secundários |
| `--mustard` | `#E6A447` | foco e acento; não usar como fundo dominante |
| `--muted` | `#59685F` | texto de apoio; valor conferido no CSS atual |
| `--line` | `#D7D2C7` | divisórias |
| `--white` | `#FFFDF8` | superfícies elevadas |

## Tipografia e composição

Fraunces (400, itálico para ênfase) em títulos, citações e números; Manrope (400/500/600/700) em corpo, navegação e botões. Não use Fraunces em navegação/botões nem Manrope em títulos display. Títulos usam tracking negativo e line-height 0.99–1.1; corpo, 14–15 px e line-height 1.65–1.9.

Use container `min(100% - 56px, 1192px)` no desktop, margens de 20 px no mobile e 16 px até 420 px. Prefira duas colunas no desktop e empilhamento mobile em ordem narrativa. Raios de cartões/botões até 3 px; sombras planas e deslocadas, sem blur difuso.

## Componentes e acessibilidade

Eyebrow usa traço mostarda de 27 px e texto verde em maiúsculas. CTA primário é verde profundo com texto creme e seta `↗`; no hover escurece e sobe 2 px. Cartões brancos têm borda fina e sombra plana; inclinações decorativas de até 2° só no desktop. Prefira `<details>/<summary>` para FAQ.

Cumprir WCAG AA, foco visível (`outline: 3px solid var(--mustard); outline-offset: 4px`), skip link, navegação por teclado e `prefers-reduced-motion`. Ícones decorativos usam `aria-hidden="true"`; botões com ícone têm `aria-label`.

## Estrutura da interface interna

A área interna é uma ferramenta de trabalho, não uma extensão da landing page. Priorize produtividade, orientação clara, navegação previsível e localização rápida de páginas, ações e estados. Mostre somente controles e informações úteis à tarefa atual; não inclua textos de efeito, slogans, ilustrações ou outros elementos meramente decorativos.

Em telas amplas, organize a aplicação em três áreas persistentes:

1. **Área da conta — superior esquerda.** Um cartão compacto identifica a pessoa autenticada e, quando pertinente, seu perfil e contexto de escola. Reúna ali apenas ações úteis da conta, como abrir preferências ou encerrar sessão.
2. **Menu de navegação — abaixo da conta, na coluna esquerda.** Apresente páginas e funcionalidades em uma lista vertical, com ícones consistentes, rótulos explícitos e estado atual claramente destacado. Agrupe itens por tarefa quando isso melhorar a localização; use badges somente para contagens ou alertas acionáveis.
3. **Área produtiva — restante da tela, ocupando pouco mais de três quartos da largura útil.** É a área principal de trabalho. Inclua título da página, contexto ou breadcrumb quando necessário, ações principais e o conteúdo funcional em tabelas, formulários, listas, cartões ou painéis adequados à tarefa.

Use menus suspensos, popovers, painéis laterais ou diálogos para ações rápidas e conteúdo contextual, permitindo concluir tarefas simples sem navegar para outra página e sem perder o contexto. Não esconda funções essenciais em controles ambíguos; ações complexas ou fluxos longos podem ter páginas próprias. Indique claramente como abrir e fechar cada conteúdo e preserve o foco e a navegação por teclado.

Reutilize a tipografia, a paleta, os componentes e os padrões de interação da identidade TRILHA. Mantenha hierarquia visual consistente entre páginas e diferencie seleção, foco, estado, ação primária e ação secundária por padrões compartilhados, não por decoração específica de cada tela.

A interface deve funcionar em todas as larguras. Em telas menores, reduza a coluna de navegação a um menu recolhível acessível ou a uma navegação compacta; mantenha a conta acessível em cabeçalho ou painel compacto e dê à área produtiva toda a largura disponível. Reorganize grades em uma coluna, adapte tabelas e formulários sem perda de informação e evite rolagem horizontal da página. Garanta alvos de toque, textos legíveis e ações principais visíveis, sem sacrificar a navegação por teclado nem o foco acessível.

As telas de autenticação, cadastro e redefinição de senhas ja estão em perfeito estado, são referências para o resto da aplicação. Reutilize seus elementos quando pertinente em todo o sistema interno e não as altere.

## Tom

Acolhedor, reflexivo e respeitoso; frases curtas e sem publicidade agressiva. Priorize “escutar”, “contexto”, “caminho”, “conversa” e “experiência”.
