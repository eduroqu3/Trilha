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

## Tom

Acolhedor, reflexivo e respeitoso; frases curtas e sem publicidade agressiva. Priorize “escutar”, “contexto”, “caminho”, “conversa” e “experiência”. Não prometa funções inexistentes, invente dados, classifique pessoas ou use linguagem de ranking/veredito.
