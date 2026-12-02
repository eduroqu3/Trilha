# Identidade visual TRILHA

Fonte de referência para alterações em templates, CSS, componentes e imagens.

## Marca e cores

Use os PNGs existentes em `static/img/`; não distorça, recolora ou recrie o logotipo. A versão horizontal é padrão no cabeçalho e rodapé; o símbolo isolado serve para favicon e usos compactos; o wordmark pode ser usado quando o símbolo já estiver presente.

| Token | Cor | Uso principal |
|---|---|---|
| `--cream` | `#FAF6EE` | Fundo principal e texto sobre verde |
| `--sand` | `#F0E9DA` | Seções e faixas alternadas |
| `--deep` | `#216B58` | Marca, títulos de destaque e CTA primário |
| `--dark` | `#243A31` | Texto e títulos principais |
| `--pale` | `#DCE8D4` | Cartões e realces suaves |
| `--sage` | `#9DBBA1` | Elementos secundários |
| `--mustard` | `#E6A447` | Acento, foco e ponto da marca; nunca fundo dominante |
| `--muted` | `#718078` | Texto de apoio |
| `--line` | `#D7D2C7` | Divisórias |
| `--white` | `#FFFDF8` | Superfícies elevadas |

## Tipografia e composição

- **Fraunces** (400, itálico para ênfase): títulos, citações e números de destaque. Não usar em navegação ou botões.
- **Manrope** (400, 500, 600, 700): corpo, navegação, botões e legendas. Não usar em títulos display.
- Títulos: `letter-spacing: -.047em`, `line-height: 0.99–1.1`. Corpo: 14–15 px, `line-height: 1.65–1.9`. Microtexto: 8–11 px, maiúsculas e tracking `0.14–0.16em`.
- Container: `min(100% - 56px, 1192px)` em desktop, margens laterais de 20 px em mobile e 16 px até 420 px. Seções usam espaçamento vertical generoso (`clamp(78px, 9vw, 125px)`).
- Prefira duas colunas no desktop e empilhamento mobile que preserve a ordem narrativa. Botões e cartões têm raio máximo de 3 px. Sombras são planas, deslocadas e sem blur difuso.

## Componentes e acessibilidade

Eyebrow: traço mostarda de 27 px e texto verde em maiúsculas. CTA primário: fundo verde profundo, texto creme e seta `↗`; no hover escurece e sobe 2 px. Botão claro: fundo creme e texto verde, apenas sobre fundo verde. Link de texto verde: seta `→` desliza 3 px no hover. Cartões brancos usam borda fina e sombra plana deslocada em `--pale` ou `--mustard`; inclinação máxima de 2° apenas no desktop, sem blur difuso. Arcos e círculos decorativos ficam em baixa opacidade.

Acessibilidade é obrigatória: contraste WCAG AA; foco visível (`outline: 3px solid var(--mustard); outline-offset: 4px`); skip link; navegação e FAQ preferencialmente com `<details>/<summary>` nativos; respeito a `prefers-reduced-motion`; ícones decorativos com `aria-hidden="true"` e botões com ícone identificados por `aria-label`.

## Tom de voz

Acolhedor, reflexivo e respeitoso; frases curtas, no presente, sem publicidade agressiva. Priorize “escutar”, “contexto”, “caminho”, “conversa” e “experiência”. Não prometa funções inexistentes, invente dados, classifique pessoas ou use linguagem de veredito/ranking.
