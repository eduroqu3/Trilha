# Plano de implementação — Nova interface visual da área interna do TRILHA

| Campo | Valor |
|---|---|
| Documento | Plano de implementação visual (área interna) |
| Projeto alvo | TRILHA atual — `C:\dev\projects\Trilha`, repositório `eduroqu3/TrilhaAtual`, branch `master` |
| Ambiente de referência | https://trilhaatual.onrender.com/conta/painel/ |
| Referência visual | https://trilha-fh17.onrender.com/ (sistema legado) + capturas em `docs/img_ref` |
| Referência de código | https://github.com/eduroqu3/Trilha (branch `ProjetoFinal`) + `static/css/app.css` publicado |
| Data | 03/12/2026 |
| Status | Interface interna publicada; Render confirmou deploy `live` em 03/12/2026. `check` e suíte aprovados (47 testes); auditoria hospedada cobriu os fluxos principais dos três perfis com dados sintéticos. Permanecem a validação formal de acessibilidade e a comparação sistemática em mobile/larguras previstas. |
| Resultado esperado | Área interna com a identidade editorial do TRILHA legado, mantendo o menu lateral atual e todo o comportamento existente |

---

## 1. Objetivo

Reproduzir, na área interna do TRILHA atual, a linguagem visual do TRILHA legado — tipografia serifada editorial, paleta creme/verde/mostarda, cartões brancos com sombra plana deslocada, rótulos em versalete, gráficos de barras mostarda — sem copiar a arquitetura de páginas do legado e sem alterar regras de negócio, rotas, permissões ou textos funcionais.

A área interna do legado é um layout de **coluna única centralizada** com cabeçalho editorial, uma barra de ações de conta à direita, um menu horizontal de 7 abas e cartões empilhados. O TRILHA atual é um **aplicativo de três zonas** (marca + conta + navegação lateral, e área produtiva à direita). O trabalho é transplantar a identidade do primeiro para o segundo, mantendo a segunda estrutura.

O que se mantém do atual:

- o menu lateral com a área da conta no topo;
- a estrutura de navegação por perfil (coordenação, professor, aluno);
- todas as rotas, views, formulários, permissões e mensagens;
- a landing page e as telas de autenticação, cadastro e redefinição de senha.

O que muda:

- todo o conteúdo à direita do menu lateral;
- o acabamento visual do próprio menu lateral (mesma estrutura, nova pele).

---

## 2. Escopo e limites

### 2.1 Dentro do escopo

| Área | O que será feito |
|---|---|
| Cabeçalho da página interna | Rótulo (eyebrow) com traço mostarda, título Fraunces grande, texto de apoio e divisória |
| Corpo das páginas | Cartões com sombra plana, grades de dimensões com histogramas, painéis de filtro, tabelas, listas de estrutura, cartões de devolutiva, pílulas de status, estados vazios, avisos |
| Menu lateral | Reestilização completa (marca, conta, navegação, sair) sem alterar a estrutura de zonas |
| Formulários | Campos, rótulos, ajuda, erros, blocos de escala 1–5 do questionário, detalhes recolhíveis (CSV) |
| Responsivo | 4 faixas: desktop amplo, tablet, celular, celular estreito |
| Acessibilidade | Foco, contraste, alvos de toque, `aria` de gráficos, `prefers-reduced-motion` |

### 2.2 Fora do escopo (congelado)

- `templates/landing.html`
- `templates/base.html` (head, fontes, `app.css`)
- `templates/accounts/auth_base.html`, `login.html`, `register.html`, `activate.html`, `activation_expired.html`, `logout.html`
- `templates/registration/*`
- `static/css/app.css` e `static/src/input.css` (base Tailwind compartilhada com a landing e a autenticação)
- `static/css/auth.css`
- Rotas, views, models, migrations, regras de anonimato, limiar de cinco respostas, textos legais
- Qualquer elemento do menu horizontal do legado (ver §7.6)

### 2.3 Alterações não visuais inevitáveis (mínimas e isoladas)

| Alteração | Motivo | Risco |
|---|---|---|
| `evaluation_metrics()` passar a devolver a distribuição 1–5 preenchida com zeros e o valor máximo | O histograma do legado tem sempre 5 colunas; hoje a distribuição só traz as notas existentes | Baixo; só adiciona chaves (`distribution` completa, `max`). Nenhuma média ou contagem muda |
| `internal_base.html` passa a carregar `workspace.css?v=2` | Cache do arquivo reescrito | Nenhum |
| Opcional: inclusão de um `<p class="page-lede">` derivado do `block intro` | Já existe no template atual | Nenhum |

Nenhuma dessas alterações muda o que o usuário vê como dado — apenas como ele é desenhado.

### 2.4 Decisões que dependem de aval antes da execução

| # | Decisão | Recomendação |
|---|---|---|
| D1 | Renomear itens do menu para o vocabulário do legado ("Gestão escolar" → "Estrutura da escola") | **Manter os rótulos atuais** na primeira entrega: há teste automatizado que verifica "Gestão escolar", "Meus resultados" e "Avaliações". Renomear depois, com ajuste do teste |
| D2 | Sombras planas em todos os cartões do painel | **Sim**, como no legado; cartões aninhados ficam sem sombra |
| D3 | Exibir "Trocar senha" no menu lateral | **Não**; a ação já vive em "Meu perfil". Evita duplicar o que o legado mostrava na barra de ações |
| D4 | Manter `id="avaliacoes"` no painel | **Sim** (teste automatizado e links `#avaliacoes` do menu) |
| D5 | Agrupar o menu lateral com subtítulos ("Escola", "Escuta", "Conversas") | **Sim**; melhora leitura com 7 itens sem quebrar o padrão do legado |

---

## 3. Fontes de referência e método

| Fonte | Uso |
|---|---|
| `docs/img_ref/Painel1.png`, `Painel2.png` | Painel da coordenação em 1879 px e 599 px |
| `docs/img_ref/GestaoUsuarios1.png`, `GestaoUsuarios2.png` | Lista de usuários, filtros, tabela, pílulas |
| `docs/img_ref/EstruturaEscola1.png`, `EstruturaEscola2.png` | Pilha de cartões de estrutura |
| `docs/img_ref/Questionario1.png`, `Questionario2.png` | Modelos de questionário, listas com ações de texto |
| `docs/img_ref/ModeloQuestionario1.png`, `ModeloQuestionario2.png` | Escala 1–5, blocos de pergunta, textarea |
| `docs/img_ref/Moderacao1.png`, `Moderacao2.png` | Cartão único, estado vazio em faixa verde clara |
| `docs/img_ref/Devolutivas1.png`, `Devolutivas2.png` | Cartões de devolutiva com pílula de status |
| Site legado autenticado | HTML e CSS reais das 7 páginas da coordenação, do professor e do aluno |
| `static/css/app.css` publicado no legado | Fonte dos valores exatos de cada componente |
| Repositório `eduroqu3/Trilha` | `docs/IDENTIDADE_VISUAL.md`, `tailwind/input.css`, templates |

Método: as capturas orientam a leitura visual; o CSS publicado dá os números; o HTML autenticado dá a anatomia dos componentes. Todos os valores deste plano vêm do CSS do legado, não de estimativa.

> Observação: o CSS do legado publicado é mais novo que o do repositório (o repositório não tem `.panel-card`, `.dimension-grid`, `.user-filter-panel`). Este plano usa a versão publicada, que é a que aparece nas capturas.

---

## 4. Diagnóstico comparativo

| Aspecto | Legado (referência) | Atual (a substituir) | Ação |
|---|---|---|---|
| Estrutura | Coluna única, máx. 1060/1120 px | Grade de 3 zonas com menu lateral fixo | **Manter o atual**; aplicar largura e ritmo do legado à coluna produtiva |
| Cabeçalho | Eyebrow + H1 enorme + lede + ações de conta | Contexto pequeno + H1 30–42 px + intro | Reconstruir com eyebrow, H1 48–72 px e lede |
| Navegação | Abas horizontais entre dois fios | Menu lateral em cartão | **Não portar as abas**; portar o vocabulário visual para o menu lateral |
| Cartões | Brancos, canto vivo, sombra `10px 11px 0` verde-clara | Brancos, canto vivo, sombra `5px 6px 0` | Aumentar deslocamento e uniformizar |
| Títulos de cartão | Fraunces 38 px, `-.047em` | Fraunces 23–31 px | Subir escala |
| Rótulos | Versalete 10 px, `.14em`, cinza-verde | Eyebrow 9 px + contexto 11 px | Padronizar como kicker |
| Dados | Cartões de dimensão com barra + histograma mostarda | Números soltos + chips "3: 2" | Criar grade de dimensões com histograma |
| Tabela | Cabeçalho verde-claro, zebra, pílulas arredondadas | Listas de cartões sem tabela | Criar tabela e pílulas |
| Formulários | Rótulos 11 px, campos 45 px, borda fina, foco mostarda | Rótulos 12 px, campos 44 px, borda verde-cinza | Afinar bordas, subir contraste |
| Escala de avaliação | 5 botões grandes 54 px, seleção verde-claro | Rádios nativos | Reimplementar como botões |
| Botões | 47 px, gap 19 px, seta ↗, sobe 2 px | 42 px, gap 8 px | Reaproximar do legado |
| Mensagens | Aviso flutuante canto inferior direito | Bloco inline no topo | Manter inline (acessível), com pele de aviso |

---

## 5. Identidade visual — especificação

### 5.1 Princípios

1. **Editorial, não "app".** Fraunces grande, muito respiro, filetes finos. Nada de cantos arredondados grandes, ícones coloridos ou sombras difusas.
2. **Papel e tinta.** Fundo creme, superfícies branco-quente, texto verde-escuro. O verde profundo é a marca; a mostarda é sempre acento.
3. **Sombra de papel.** Toda elevação é uma cópia deslocada e opaca, sem desfoque, como papel sobre papel.
4. **Dados com contexto.** Nenhum número aparece sozinho: média + escala + quantidade + recorte. Gráficos são barras chapadas, sem eixos, sem 3D, sem animação.
5. **Silêncio institucional.** Nenhum ranking, nenhum veredito, nenhum dado inventado no sistema interno.

### 5.2 Paleta

| Token | Hex | Uso canônico | Não usar para |
|---|---|---|---|
| `--cream` | `#FAF6EE` | Fundo do aplicativo e da coluna produtiva; texto sobre verde | Texto sobre branco (contraste insuficiente) |
| `--sand` | `#F0E9DA` | Faixas alternadas, blocos de comentário aprovado | Cartões principais |
| `--deep` | `#216B58` | Marca, ação primária, valores numéricos, barras de progresso, títulos de seção | Fundo dominante de página inteira (exceto destaques pontuais) |
| `--dark` | `#243A31` | Texto principal, bloco de conta do menu | Texto de apoio |
| `--pale` | `#DCE8D4` | Destaques suaves, fundos de métrica, sombra plana, cabeçalho de tabela, estado vazio | Texto |
| `--sage` | `#9DBBA1` | Sombras de cartões secundários, ícones decorativos, bordas de hover | Texto pequeno |
| `--mustard` | `#E6A447` | Traço do eyebrow, barras do histograma, foco, marcador de item ativo | Fundo dominante, texto sobre branco |
| `--muted` | `#59685F` | Texto de apoio, legendas, kickers | Texto principal |
| `--line` | `#D7D2C7` | Divisórias, bordas de campo e de cartão | Sombras |
| `--white` | `#FFFDF8` | Cartões, campos, superfícies elevadas | Fundo da página |

Bordas de cartão no legado usam um tom levemente mais quente que `--line`: `#e5dfd4`. Manter como `--card-line`.

Cores funcionais (fora da paleta, herdadas do legado, uso restrito):

| Papel | Texto | Fundo |
|---|---|---|
| Erro / perigo | `#9d4d37` (hover `#743626`) | `#f7e4de` |
| Alerta | `#60400f` | `#fff1cf` / borda `#b27b2d` |
| Status ativo | `#315b45` | `#e6f0e5` |
| Status inativo | `#76503b` | `#f3e8dd` |
| Zebra de tabela | — | `#fcfbf8` |
| Bloco de criação | — | `#fbfaf6` |

Regra de ouro: **mostarda nunca é fundo dominante e nunca é cor de texto corrido**; verde profundo nunca é usado como texto sobre `--pale` em corpo menor que 12 px sem checagem de contraste.

### 5.3 Tipografia

| Papel | Fonte | Peso | Regras |
|---|---|---|---|
| Títulos (H1, H2, números de destaque, citações, nomes de cartão de devolutiva) | Fraunces | 400 | `letter-spacing: -.047em`, `line-height: .99–1.15`, nunca em maiúsculas |
| Interface (navegação, corpo, botões, rótulos, tabelas) | Manrope | 400/500/600/700 | `line-height: 1.55–1.9` |
| Itálico de marca | Fraunces itálico | 400 | Só em palavras-chave de títulos grandes; verde profundo sobre creme |

Proibições herdadas: Fraunces em botão ou navegação; Manrope em H1/H2; caixa alta em Fraunces; peso 700 em títulos grandes.

### 5.4 Escala tipográfica da área interna

| Elemento | Tamanho | Peso | Tracking | Cor | Observação |
|---|---|---|---|---|---|
| Eyebrow | 10 px | 700 | `.16em` | `--deep` | Versalete; traço mostarda 27 × 1 px, gap 11 px, margem inferior 21 px |
| H1 da página | `clamp(48px, 5.4vw, 72px)` | 400 Fraunces | `-.047em` | `--dark` | `line-height: .99`; margem inferior 16 px |
| Lede da página | 14 px | 400 | — | `--muted` | `line-height: 1.9`; largura máx. 650–680 px |
| Kicker de cartão | 10 px | 700 | `.14em` | `--muted` | Versalete; margem inferior 7 px |
| H2 de cartão | 38 px (padrão) / `clamp(30px, 3vw, 40px)` (painel) | 400 Fraunces | `-.047em` | `--dark` | `line-height: 1.1`; margem inferior 9–18 px |
| H3 interno | 14 px | 700 Manrope | — | `--dark` | Cabeçalho de dimensão |
| H3 serifado (devolutiva) | 24 px | 400 Fraunces | `-.03em` | `--dark` | — |
| Corpo | 13 px | 400 | — | `--dark` | `line-height: 1.65–1.7` |
| Apoio | 11–12 px | 400 | — | `--muted` | Legendas, ajuda, contagens |
| Microtexto | 9–10 px | 700 | `.1–.12em` | `--muted`/`--deep` | Pílulas, cabeçalho de tabela, rótulos de bloco |
| Número de destaque | 24 px (métrica) / 32–44 px (média) | 400 Fraunces | `-.06em` | `--deep` | Sempre acompanhado de contexto |

Corpo global do projeto é 15 px; dentro do conteúdo interno usamos 12–14 px, como no legado, sem descer abaixo de 11 px para texto legível (microtexto decorativo pode ir a 9 px).

### 5.5 Espaçamento e grid

| Parâmetro | Valor |
|---|---|
| Ritmo base | múltiplos de 2; escala usada: 4, 6, 8, 9, 12, 14, 16, 18, 20, 22, 28, 30, 42, 48 |
| Gap entre cartões | 28 px (legado `margin-top: 28px`) |
| Gap entre colunas de cartões | 28 px |
| Padding de cartão | `clamp(30px, 4vw, 39px)` (cartão editorial) / `clamp(22px, 3vw, 34px)` (cartão de estrutura) / 20 px (cartão de devolutiva) / 18 px (cartão de dimensão) |
| Padding de seção da página | topo `clamp(54px, 8vw, 88px)`; base 88 px |
| Largura máxima da coluna produtiva | 1120 px (painel e gestão) / 1060 px (demais) / 860 px (página do professor, quando centralizada) |
| Padding lateral da coluna produtiva | `clamp(20px, 2.6vw, 36px)` |
| Largura do menu lateral | `clamp(232px, 19vw, 272px)` |
| Gap entre menu e conteúdo | `clamp(18px, 2.2vw, 30px)` |
| Padding do aplicativo | `clamp(16px, 2vw, 28px)` |

O conteúdo **não** é centralizado como no legado (a coluna esquerda já ancora a composição): alinha-se à esquerda com largura máxima, mantendo o ar editorial pelo respiro vertical.

### 5.6 Bordas, raios e sombras

| Elemento | Raio | Sombra |
|---|---|---|
| Cartões | 0 (canto vivo) | `10px 11px 0 rgba(220, 232, 212, .8)` |
| Cartão de questionário | 0 | `11px 12px 0 rgba(220, 232, 212, .85)` |
| Cartão da marca (menu) | 0 | `4px 5px 0 var(--pale)` |
| Painel móvel do menu | 0 | `5px 6px 0 var(--pale)` |
| Botões | 3 px | Nenhuma; hover sobe 2 px |
| Campos | 2 px (campo), 4 px (busca) | Nenhuma |
| Pílula de status de usuário | 20 px | Nenhuma |
| Pílula de devolutiva | 0 | Nenhuma |
| Blocos de destaque | 0 | Nenhuma |

Nunca usar `box-shadow` com desfoque, `border-radius` acima de 4 px em blocos, gradientes ou vidro fosco.

### 5.7 Motivos gráficos

- **Traço mostarda** de 27 × 1 px antes do eyebrow — assinatura da marca.
- **Filete fino** `--line` separando cabeçalho, itens de lista e blocos internos.
- **Barra de progresso** chapada: trilho `--line` de 9 px, preenchimento `--deep`.
- **Histograma** de 5 colunas mostarda, base `--line`, altura 98 px, números 10 px em `--muted`.
- **Barras decorativas** (opcional, em destaques): 7 px de largura, base arredondada, `--sage`.
- **Losango mostarda** com borda fina como marcador de etapa (usar apenas em estados de processo, se necessário).
- **Setas tipográficas**: `↗` em ações (sobe/abre), `→` em links de texto (desliza 3 px no hover), `←` em retorno.

### 5.8 Microcopy e tom

- Acolhedor e reflexivo; frases curtas, presente do indicativo.
- Vocabulário: *escutar, contexto, caminho, conversa, experiência*.
- Versalete em rótulos de seção, sempre curto (1–3 palavras): `ACOMPANHAMENTO`, `CICLOS PUBLICADOS`, `PESSOAS E ACESSOS`, `ORGANIZAÇÃO DA ESCOLA`, `MODELOS DE ESCUTA`, `CUIDAR DA ESCUTA`, `TRANSFORMAR ESCUTA EM CONVERSA`.
- Proibido: "nota final", "ranking", "o melhor professor", promessa de anonimato absoluto, dado fictício.
- Todo indicador informa período, contexto e quantidade; dado insuficiente é explicado, não escondido em silêncio.

### 5.9 Acessibilidade (não negociável)

- Contraste mínimo WCAG AA em todo texto (revisar `--muted` sobre `--pale` e mostarda sobre branco — usar mostarda só como grafismo).
- Foco: `outline: 3px solid var(--mustard); outline-offset: 4px` (3 px em elementos densos).
- Alvos de toque ≥ 44 × 44 px; exceção para ações de texto em linhas de tabela (mín. 40 px de altura com espaçamento).
- Skip link no topo do aplicativo (já existe).
- `aria-label` em todo histograma ("Distribuição de respostas de 1 a 5 para *dimensão*"); `aria-hidden="true"` em setas decorativas.
- Tabelas com `<thead>`, `scope="col"`, `<caption class="sr-only">` quando o título estiver fora.
- `<details>/<summary>` nativos para filtros avançados e importação CSV; nenhum menu depende de JS.
- `prefers-reduced-motion`: zerar transições e deslocamentos.
- Filtros de busca nunca ocultam conteúdo de forma irreversível sem botão "Limpar".

---

## 6. Arquitetura do layout interno

### 6.1 Zonas persistentes

```
┌────────────────────────────────────────────────────────────────────────────┐
│ .internal-app  (grid: menu | conteúdo; padding clamp(16px,2vw,28px))       │
│                                                                            │
│  ┌──────────────────────┐   ┌────────────────────────────────────────────┐ │
│  │ .internal-sidebar    │   │ .internal-main                             │ │
│  │  sticky, 100svh-40px │   │                                            │ │
│  │                      │   │  ┌──────────────────────────────────────┐  │ │
│  │  1. marca (cartão)   │   │  │ .internal-page-header                │  │ │
│  │  2. conta (bloco      │   │  │  eyebrow · h1 · lede                 │  │ │
│  │     verde-escuro)    │   │  │  divisória 1px                       │  │ │
│  │  3. navegação        │   │  └──────────────────────────────────────┘  │ │
│  │     (cartão branco)  │   │                                            │ │
│  │  4. sair             │   │  .internal-content (grid, gap 28px)        │ │
│  │                      │   │   cartão · cartão · colunas · cartão       │ │
│  └──────────────────────┘   └────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────────┘
```

### 6.2 Regras de composição

- O menu lateral é **sticky** e ocupa a altura da viewport menos o padding; a navegação rola internamente se houver muitos itens.
- A coluna produtiva começa com o cabeçalho e termina com o último cartão; o padding inferior é 30 px + 88 px de respiro de página.
- Entre cartões: 28 px. Dentro de cartões: 18 px entre blocos, 14 px entre linhas.
- Colunas de cartões (ex.: "Abrir um recorte" + "Professores"): `grid-template-columns: minmax(0, 1.12fr) minmax(300px, .88fr)`, gap 28 px, `align-items: start`.
- Nunca colocar um cartão dentro de outro cartão com sombra; aninhamento usa borda e fundo (`--cream`, `--pale` ou `#fbfaf6`).

### 6.3 Cabeçalho da página

| Peça | Especificação |
|---|---|
| Eyebrow | 10 px/700, `.16em`, `--deep`, versalete, traço mostarda antes, margem inferior 21 px |
| H1 | Fraunces 400, `clamp(48px, 5.4vw, 72px)`, `-.047em`, `.99`, `--dark`, máx. 700–800 px, margem inferior 16 px |
| Lede | 14 px, `--muted`, 1.9, máx. 650 px |
| Divisória | `border-bottom: 1px solid var(--line)`, `padding-bottom: 22px` |
| Ações da página | Quando houver, alinhadas à direita na mesma linha da lede (sem barra separada) |

O cabeçalho atual mostra "Papel · Escola" em 11 px acima do H1. Essa informação já está no bloco de conta do menu; a recomendação é **removê-la do cabeçalho** para não competir com o eyebrow. Se for mantida, entra como linha de 11 px `--muted` **abaixo** da lede, nunca acima do eyebrow.

### 6.4 Faixas responsivas

| Faixa | Comportamento |
|---|---|
| ≥ 1120 px | Menu fixo; colunas de cartões lado a lado; grades de dimensão 3–4 colunas |
| 1050–1119 px | Filtros em 2 colunas; painéis ainda lado a lado |
| 860–1049 px | Menu 205 px, gaps 16 px, logo 128 px |
| 820–859 px | Colunas de cartões empilhadas |
| 680–819 px | Tabelas rolam horizontalmente dentro do cartão; filtros em 1–2 colunas |
| ≤ 679 px | Menu vira cabeçalho fixo + painel recolhível; conteúdo em largura total; sombras reduzidas para `8px 9px` |
| ≤ 420 px | Padding 10 px; ações de linha empilham; botões de formulário em largura total; logo 108 px |

---

## 7. Menu lateral — junção das duas linguagens

### 7.1 Princípio da junção

O menu lateral é **estrutura do sistema atual, pele do sistema legado**. Nada da barra horizontal do legado é transportado como navegação; dela aproveitamos apenas o vocabulário tipográfico: Manrope 12 px/700, verde profundo, hover escurecendo para `--dark`, filetes finos e ausência de ícones.

### 7.2 Anatomia

| Bloco | Especificação visual | Comportamento |
|---|---|---|
| **1. Marca** | Cartão branco, borda `#e5dfd4`, sombra `4px 5px 0 var(--pale)`, padding 9 × 12 px, logo 142 px (128 px em tablet, 120 px no mobile) | Link para o painel; `aria-label="TRILHA — ir ao painel interno"` (mantido) |
| **2. Conta** | Bloco `--dark`, texto `--white`, borda 1 px `--dark`, padding 15 px, grade 42 px + 1fr, gap 10 px | Informativo + link "Perfil" |
| 2.1 Avatar | Círculo 40 px, fundo `--pale`, inicial em Fraunces 18 px `--dark` | `aria-hidden` |
| 2.2 Nome | 12 px/700, `--white`, truncado com reticências | — |
| 2.3 Papel · Escola | 10 px, `#dce8d4`, 1.45 | Duas linhas quando necessário |
| 2.4 "Perfil" | 10 px/700, `#f4d69c`, sublinhado 3 px de offset | Foco visível mostarda |
| **3. Navegação** | Cartão branco, borda `--line`, padding 14 × 10 px, rolagem interna | `aria-label="Menu principal"` |
| 3.1 Rótulo de grupo | 10 px/700, `.12em`, versalete, `--muted`, margem 8 px | "Navegação" no primeiro grupo; demais grupos com rótulo próprio |
| 3.2 Item | Altura mín. 40 px, padding 9 × 10 px, 12 px/600, borda esquerda 3 px transparente, cor `--dark` | — |
| 3.3 Hover | Fundo `--cream`, texto `--deep` | Transição 150 ms |
| 3.4 Atual | Fundo `--pale`, texto `--deep`, borda esquerda 3 px `--mustard`, peso 700 | `aria-current="page"` |
| **4. Sair** | Botão de largura total, 42 px, fundo transparente, borda `--line`, 12 px/700, texto `--dark` | Hover `--white` + texto `--deep`; POST com CSRF (mantido) |

Nota sobre o estado atual: hoje o item ativo é **fundo verde profundo com texto branco**. A proposta troca por **fundo verde-claro com texto verde profundo e traço mostarda à esquerda** — mais próximo do filete mostarda do eyebrow e da pílula clara do legado, e menos pesado quando há 7 itens.

### 7.3 Estrutura dos grupos (D5)

```
Navegação            ← rótulo do primeiro grupo (mantém o texto atual)
  Painel
Escola
  Gestão escolar
  Abrir período
  Dados da escola
Escuta
  Avaliações
  Devolutivas
  Avisos
Conta
  Meu perfil
```

Os rótulos de grupo são puramente visuais (texto de 10 px), sem `role="group"` obrigatório; se adotados, usar `<nav>` + `<ul>` por grupo com `aria-labelledby` apontando para o rótulo.

### 7.4 Itens por perfil

**Coordenação**

| Ordem | Item | Destino | Estado ativo (`resolver_match.url_name`) |
|---|---|---|---|
| 1 | Painel | `accounts:dashboard` | `dashboard` |
| 2 | Gestão escolar | `accounts:school_management` | `school_management`, `classroom_create`, `subject_create`, `teaching_assignment_create`, `temporary_credential` |
| 3 | Abrir período | `accounts:evaluation_period_create` | `evaluation_period_create` |
| 4 | Dados da escola | `accounts:school` (só para o criador da escola ativa) | `school`, `school_delete` |
| 5 | Avaliações | `accounts:dashboard#avaliacoes` | `evaluation_results` |
| 6 | Devolutivas | `accounts:feedback_list` | `feedback_list`, `feedback_start`, `feedback_detail` |
| 7 | Avisos | `accounts:announcement_manage` | `announcement_manage` |
| 8 | Meu perfil | `accounts:profile` | `profile` |

**Professor**

| Ordem | Item | Destino | Estado ativo |
|---|---|---|---|
| 1 | Painel | `accounts:dashboard` | `dashboard` |
| 2 | Meus resultados | `accounts:dashboard#avaliacoes` | `evaluation_results` |
| 3 | Incluir aluno | `accounts:invite` | `invite` |
| 4 | Devolutivas | `accounts:feedback_list` | `feedback_list`, `feedback_detail` |
| 5 | Meu perfil | `accounts:profile` | `profile` |

**Aluno**

| Ordem | Item | Destino | Estado ativo |
|---|---|---|---|
| 1 | Painel | `accounts:dashboard` | `dashboard` |
| 2 | Avaliações | `accounts:dashboard#avaliacoes` | `student_evaluation` |
| 3 | Avaliar coordenação | `accounts:coordinator_rating` | `coordinator_rating` |
| 4 | Avisos | `accounts:announcement_list` | `announcement_list` |
| 5 | Meu perfil | `accounts:profile` | `profile` |

### 7.5 Correspondência com o menu do legado

| Menu horizontal do legado | No TRILHA atual | Tratamento |
|---|---|---|
| Painel | Painel | Item 1 |
| Usuários | Gestão escolar → bloco "Contas da escola" | Sem item próprio; a lista de usuários vive dentro da gestão |
| Estrutura | Gestão escolar | Mesmo destino; mantém rótulo atual (D1) |
| Questionários | — (questionários fixos de cinco perguntas) | Não criar item; sem tela equivalente |
| Ciclos | Abrir período + Avaliações | Dividido em dois itens já existentes |
| Moderação | Avaliações → "Comentários moderados" | Sem item próprio; a moderação ocorre no contexto do resultado |
| Devolutivas | Devolutivas | Item equivalente |
| — | Avisos | Item novo em relação ao legado, mantido |
| — | Dados da escola / Meu perfil | Itens de conta, mantidos |

### 7.6 O que **não** será implementado do legado

- A barra horizontal `coord-nav` com as sete abas entre dois filetes.
- A barra `account-actions` no topo do conteúdo ("Trocar senha" + "Sair ↗") — substituída pelo bloco de conta e pelo botão "Sair" do menu.
- O link "Voltar" dentro do conteúdo (a navegação lateral cumpre o papel).
- Cabeçalho e rodapé institucionais da landing.
- Navegação parcial por AJAX (`data-partial-nav`) do legado.
- Os títulos de página do legado como se fossem rotas ("Gestão de Usuários", "Estrutura da escola") — usamos os títulos funcionais atuais, com o eyebrow do legado.

### 7.7 Mobile

- Até 679 px: o menu lateral some; aparece o cabeçalho fixo com logo + botão "Menu" (padrão `<details>`).
- O painel recolhível repete marca, conta, navegação e sair, em cartão creme com sombra `5px 6px 0 var(--pale)`, largura `min(88vw, 340px)`, altura máx. `75svh`, rolagem interna.
- Itens do menu móvel: 13 px/600, separados por filete `#eee9df`, padding 10 px vertical; último item (perfil) em verde profundo.
- O resumo de página no mobile mantém eyebrow 10 px, H1 `clamp(27px, 8vw, 36px)`, lede 13 px.

---

## 8. Biblioteca de componentes

Nomes de classe: os componentes novos adotam **os nomes do legado** (`panel-card`, `dimension-grid`, `status-pill`…), porque não colidem com nada em `app.css`/`auth.css` — foi verificado — e isso facilita a comparação lado a lado durante a implementação. Todo seletor é prefixado por `.internal-app` para garantir isolamento.

### 8.1 Botões

| Variante | Especificação | Uso |
|---|---|---|
| Primário | 47 px, `0 20px`, raio 3, fundo `--deep`, texto `--white`, 12 px/700, gap 19 px; `span` 17 px para a seta; hover `--dark` + `translateY(-2px)` | Ação principal do cartão |
| Secundário | 42–47 px, fundo `--pale`, texto `--deep`, borda 1 px `--line`; hover `#e8eee4` | Ações alternativas, "Adicionar turma" |
| Claro | Fundo `--cream`, texto `--deep` | Só sobre fundo verde |
| Texto | 11 px/700, `--deep`, sem fundo; hover `--dark` + sublinhado | "Remover", "Editar", "Pré-visualizar", "Limpar filtros" |
| Perigo (texto) | `#9d4d37`; hover `#743626` | "Apagar", "Excluir" |
| Perigo (bloco) | Fundo `#9e3d30`, texto branco | Confirmação de exclusão de escola |
| Envio de painel | Largura total, 42 px, fundo `--deep`, texto branco, conteúdo entre rótulo e `↗` | "Abrir turma ↗", "Abrir disciplina ↗" |
| Compacto | 40 px | Dentro de linhas de tabela/lista |

Regra: em cartões, o botão principal alinha à esquerda (`justify-self: start`), exceto formulários de criação centralizados do legado ("Criar modelo" ocupava a largura total) — nesse caso, largura total.

### 8.2 Cartão (`.panel-card` / `.coord-card` / `.structure-card` / `.feedback-card`)

```
fundo        var(--white)
borda        1px solid #e5dfd4
raio         0
padding      clamp(30px, 4vw, 39px)
sombra       10px 11px 0 rgba(220,232,212,.8)
margem topo  28px (primeiro cartão: 0)
```

Cabeçalho interno: kicker + H2, `padding-bottom: 17px`, `border-bottom: 1px solid var(--line)`.

### 8.3 Métricas e gráficos

| Componente | Especificação |
|---|---|
| `.metric-grid` | 3 colunas, gap 12 px; 1 coluna abaixo de 700 px |
| `.metric-card` | Altura mín. 96 px, padding 18 px, fundo `--pale`; rótulo 11 px/700 versalete `.08em` `--muted`; valor 24 px `--deep` com 12 px de margem superior; nota 11 px `--muted` |
| `.bar-chart` / `.bar-row` | Gap 14 px; rótulo 12 px `--dark` entre nome e percentual; trilho 9 px `--line`; preenchimento `--deep` |
| `.dimension-grid` | `repeat(auto-fit, minmax(220px, 1fr))`, gap 14 px |
| `.dimension-card` | Padding 18 px, borda `--line`, fundo `--white` |
| `.dimension-head` | Título 14 px/700 + valor 24 px `--deep` |
| `.dimension-track` | 9 px, fundo `--line`, preenchimento `--deep`, margem superior 7 px |
| `.histogram` | 5 colunas, altura 98 px, gap 6 px, base `1px solid var(--line)`, barra mostarda com `min-height: 2px`, números 10 px |
| `.chart-caption` | 11 px `--muted`, 1.5, margem superior 9 px |

Cada gráfico recebe `aria-label` descritivo. O histograma é decorativo para leitor de tela quando o valor textual já existe ao lado — nesse caso `aria-hidden="true"` na coluna das barras e o `aria-label` no contêiner.

### 8.4 Filtros e busca

| Componente | Especificação |
|---|---|
| `.user-filter-panel` | Grade `minmax(200px,1.5fr) repeat(3, minmax(140px,1fr)) auto`, gap 14 px, padding 18 px, fundo `--pale`, borda `--line`; 2 colunas ≤ 1050 px; 1 coluna ≤ 760 px |
| Rótulos do filtro | 11 px/700 `--deep`, gap 6 px |
| Campos do filtro | 43 px, fundo `--white`, borda `--line`, raio 2 px, 12 px |
| `.filter-input` | 44 px, padding esquerdo 40 px, ícone de lupa SVG inline (`#59685F`), raio 4 px; foco: borda `--deep` + `outline: 3px rgba(230,164,71,.35)` |
| `.structure-search` | Largura `min(360px, 36vw)`, mínimo 210 px; rótulo 11 px/700 |
| "Limpar filtros" | Botão de texto alinhado à base da grade |

### 8.5 Tabela

```
.wk-table-wrap   overflow-x auto; border 1px solid var(--line)
table            12px; border-collapse; text-align left; min-width 1080px; table-layout fixed
th               10px/700 versalete .12em --deep; fundo --pale; padding 14px 10px; vertical-align middle
td               padding 12px 10px; border-top 1px solid var(--line); vertical-align middle; 1.5
tbody tr:nth-child(even)   #fcfbf8
```

Colunas da lista de usuários: 17% nome, 21% e-mail, 13% papel, 11% status, 22% acesso inicial, 16% ações.

Pílulas:

- `.user-status-badge` — raio 20 px, 10 px/700, altura mín. 25 px; ativo `#315b45`/`#e6f0e5`; inativo `#76503b`/`#f3e8dd`.
- `.status-pill` — canto vivo, 9 px/700 versalete `.1em`, padding 6 × 8 px, `--deep` sobre `--pale` (devolutivas: Rascunho, Compartilhada, Concluída).

### 8.6 Listas

| Lista | Uso | Especificação |
|---|---|---|
| `.structure-list` | Turmas, disciplinas, vínculos | `li` flex entre, padding 13 px 2 px, `border-top` `--line`, último com `border-bottom`; texto 13 px; secundário 11 px `--muted`; ação "Remover" à direita em botão de texto |
| `.coord-list` | Ciclos, modelos | Padding 13 px vertical, filete entre itens; item composto com bloco de texto e bloco de ações |
| `.teacher-directory` | Professores | `li` flex entre, padding 15 px, filete; nome em 13 px/700 `--deep` sublinhado no hover; status 11 px `--muted` |
| `.safe-list` | Contextos com leitura | Igual ao diretório, sem link |
| `.workspace-list` | Painel | `li` flex com quebra, gap 8 × 16 px, filete `#ebe7df` |
| `.management-list` | Gestão escolar | Mesma base da `workspace-list` |

### 8.7 Formulários

| Elemento | Especificação |
|---|---|
| Rótulo | 11 px/700 `--dark`, margem inferior 6 px |
| Campo | Altura mín. 45 px, padding 8 × 11 px, borda 1 px `--line`, raio 2 px, fundo `--white` |
| Textarea | Altura mín. 105 px (formulário) / 116 px (texto livre de avaliação), 1.6 |
| Foco | `border-color: --deep` + `outline: 3px solid var(--mustard); outline-offset: 2px` |
| Ajuda | 12 px `--muted`, 1.6, margem `-3px 0 18px` |
| Erro de campo | 11 px `#9d4d37` |
| Erro geral | Bloco com borda esquerda 3 px `#9e3d30`, fundo `#f7e4de` |
| Bloco recolhível (CSV) | Borda superior `--line`, `summary` como botão secundário com `+`/`−` à direita |
| Bloco de criação | Fundo `#fbfaf6`, borda `--line`, padding 18 px, botão `min(100%, 280px)` |

### 8.8 Escala de avaliação (assinatura do questionário)

```
.question-field        border-top 1px --line; padding 25px 0
legend                 20px Fraunces 400, -.025em, 1.2, margem inferior 14px
.scale-options         grid 5 colunas, gap 8px
.scale-option          altura mín. 54px, centro, borda 1px --line, texto 16px/700 --deep
.scale-option:hover    borda --deep, translateY(-2px)
.scale-option:checked  fundo --pale, borda --deep, inset 0 -3px 0 --deep
.scale-hint            flex entre, 10px --muted, margem superior 9px
                       ("Pouco satisfatório" | "Estou satisfeito(a) com")
```

No mobile: gap 5 px, altura 48 px. O rádio real fica oculto (1 px, opacidade 0) e o foco é desenhado no contêiner via `:focus-within`.

### 8.9 Devolutivas

```
.feedback-card            padding 20px; borda --line; fundo --white
.feedback-card-heading    flex entre; border-bottom --line; padding-bottom 15px
  kicker (nome do período) 10px/700 .14em --muted
  h3                      24px Fraunces -.03em --dark
  .status-pill            à direita
.feedback-label           10px/700 .12em --deep versalete
.feedback-copy            13px 1.7
.feedback-response        padding 15px; fundo --pale
.feedback-actions         flex com gap 14 × 24 px; margem superior 20 px
```

No mobile: cabeçalho empilha (título acima, pílula abaixo).

### 8.10 Destaques, avisos e estados

| Componente | Especificação | Uso |
|---|---|---|
| `.reading-note` | Borda esquerda 3 px mostarda, fundo `--pale`, padding 18 × 20 px; H2 13 px `--deep`; texto 13 px `--muted` | "Como ler estes dados" |
| `.safe-message` | Fundo `--pale`, padding 14 × 16 px, 13 px | Ocultação por limiar |
| `.threshold-note` | Borda esquerda 3 px mostarda, fundo `#fff7e8`, 12 px | Dado insuficiente |
| `.empty-state` | Fundo `--pale`, padding 18 px, 13 px `--muted` | Nenhum ciclo, nenhum comentário |
| `.internal-message` | Borda esquerda 3 px; sucesso `--deep`, erro `#9e3d30`, alerta `#b27b2d`, info `--sage`; fundo correspondente claro | Mensagens do Django |
| `.danger-panel` | Borda `#dfb8aa`, borda esquerda 4 px `#a84738`, fundo `#f7e4de` | Exclusão de escola |
| `.announcement-card` | Cartão branco com metadados em pílula `--pale`; lido em `#f6f4ee` | Avisos |

### 8.11 Thread de devolutiva

- Mensagens alinhadas em coluna, largura máxima `min(82%, 700px)`.
- Mensagem da outra parte: fundo `--white`, borda `--line`.
- Mensagem própria: fundo `--pale`, borda `#c2d3bf`, alinhada à direita.
- Metadados (autor/tempo): 10 px `--muted` acima do texto.
- Texto: 13 px, 1.65, `overflow-wrap: anywhere`.

### 8.12 Perfil e credenciais

- Lista de metadados em duas colunas por linha, filete `#ebe7df`, rótulo 11 px `--muted`, valor 12 px/700 alinhado à direita.
- Credencial provisória em `code` 13 px `--deep` com quebra de palavra.
- No mobile (≤ 420 px), cada linha empilha com rótulo acima.

---

## 9. Mapa de páginas e fluxo de navegação

### 9.1 Entrada e fluxo geral

```
/ (landing — fora do escopo)
  └── /conta/entrar/  (fora do escopo)
        └── /conta/painel/  ← destino único após login
              ├── COORDENAÇÃO
              │     ├── Painel
              │     │     ├── Gestão escolar ──> blocos Turmas/Disciplinas/Vínculos/Contas
              │     │     │        ├── + Turma / + Disciplina / + Vínculo (formulários)
              │     │     │        ├── Credencial provisória de pessoa
              │     │     │        └── Convidar pessoas
              │     │     ├── Abrir período
              │     │     │        └── (volta ao painel com período criado)
              │     │     ├── Avaliações ──> Resultados por avaliação
              │     │     │        ├── PDF / CSV
              │     │     │        └── Moderar comentário (POST no local)
              │     │     ├── Devolutivas ──> lista ──> detalhe (thread)
              │     │     │        └── Nova devolutiva
              │     │     ├── Avisos ──> publicar + publicações recentes
              │     │     └── Dados da escola ──> excluir escola
              │     └── Meu perfil ──> trocar senha
              ├── PROFESSOR
              │     ├── Painel ──> Meus resultados ──> Resultados por avaliação
              │     ├── Incluir aluno
              │     ├── Devolutivas ──> detalhe (responder)
              │     └── Meu perfil ──> trocar senha
              └── ALUNO
                    ├── Painel ──> Avaliações ──> questionário (escala 1–5)
                    ├── Avaliar coordenação (nota única, 90 dias)
                    ├── Avisos ──> marcar como lido
                    └── Meu perfil ──> trocar senha
```

### 9.2 Regras de fluxo

- O painel é o único ponto de entrada; cada perfil vê um conjunto próprio de cartões.
- Toda página interna tem exatamente **uma** ação primária no cabeçalho do cartão, quando existe ação.
- Retornos usam link de texto com `←` no rodapé do cartão, não botão.
- Nenhuma tela nova é criada: o plano reorganiza visualmente as rotas existentes.
- Filtros e buscas continuam server-side (nada de AJAX novo).

### 9.3 Títulos, eyebrows e estrutura por página

| Rota (nome) | Título (H1) | Eyebrow | Estrutura de conteúdo |
|---|---|---|---|
| `dashboard` (coordenação) | Painel | `COORDENAÇÃO · ESCUTA PUBLICADA` | Nota "Como ler estes dados"; cartão "Visão da escola" (métricas); cartão "Períodos e resultados"; colunas: "Períodos" + "Comunicação"; cartão "Avaliação da coordenação" |
| `dashboard` (professor) | Painel | `ESCUTA PUBLICADA` | Nota de leitura; cartão "Minhas turmas e disciplinas"; cartão "Minhas avaliações"; cartão "Avaliação da coordenação"; cartão "Devolutivas" |
| `dashboard` (aluno) | Painel | `UMA ESCUTA COM CUIDADO` | Cartão prioritário "Avaliações de professores" (borda superior verde 3 px); cartão "Minhas turmas"; cartão "Avaliar a coordenação"; cartão "Avaliações gerais"; cartão "Avisos" |
| `school_management` | Gestão escolar | `PESSOAS E ACESSOS` | Pilha de cartões de estrutura: Turmas, Disciplinas, Vínculos (busca + "Adicionar" + lista); cartão "Contas da escola" com tabela e filtros; ações de convite |
| `evaluation_period_create` | Abrir período de avaliação | `ABRIR ESPAÇO DE ESCUTA` | Cartão de formulário em duas colunas (datas), escopo com opções em cartões selecionáveis |
| `evaluation_results` | Resultados da avaliação | `SÍNTESE DA ESCUTA` | Cartão de resumo (contagem + PDF/CSV); cartão "Resultados por pergunta" em grade de dimensões com histograma; cartão "Comentários moderados"; cartão "Coordenação · últimos 12 meses" |
| `feedback_list` | Devolutivas pedagógicas | `TRANSFORMAR ESCUTA EM CONVERSA` | Ação "Nova devolutiva"; grade de cartões de devolutiva com pílula de status |
| `feedback_start` | Nova devolutiva | `TRANSFORMAR ESCUTA EM CONVERSA` | Cartão de formulário (período, professor, pontos) com botão de envio de largura total |
| `feedback_detail` | Conversa de devolutiva | `TRANSFORMAR ESCUTA EM CONVERSA` | Cartão de contexto + thread + formulário de resposta |
| `announcement_manage` | Gestão de avisos | `COMUNICAÇÃO` | Cartão "Publicar aviso" + cartão "Publicações recentes" |
| `announcement_list` | Avisos da escola | `COMUNICAÇÃO` | Lista de cartões de aviso com metadados em pílula e ação de leitura |
| `invite` | Convidar pessoas | `ABRIR CAMINHOS` | Cartão de formulário + cartão de instruções |
| `profile` | Meu perfil | `CUIDAR DO ACESSO` | Cartão de dados (lista de metadados) + cartão de senha |
| `password_change` | Trocar senha | `CUIDAR DO ACESSO` | Cartão de formulário |
| `temporary_credential` | Credencial provisória | `CUIDAR DO ACESSO` | Cartão com destaque mostarda + lista de credencial |
| `student_evaluation` | Avaliação do professor | `UMA ESCUTA COM CUIDADO` | Cabeçalho de contexto; nota "Escuta com cuidado"; cartão de questionário com blocos de escala e dois textos livres |
| `coordinator_rating` | Avaliar a coordenação | `AVALIAÇÃO CONTÍNUA` | Cartão com escala de 5 botões + botão de envio |
| `school` | Dados da escola | `CUIDAR DA ESCOLA` | Cartão de formulário + zona de atenção |
| `school_delete` | Excluir escola | `AÇÃO IRREVERSÍVEL PARA OS ACESSOS` | Painel de perigo + formulário de confirmação |

---

## 10. Fichas detalhadas das páginas principais

### 10.1 Painel (coordenação) — página de referência

Correspondência com `docs/img_ref/Painel1.png` e `Painel2.png`, adaptada à coluna única à direita do menu.

1. **Cabeçalho** — eyebrow `COORDENAÇÃO · ESCUTA PUBLICADA`; H1 "Painel"; lede "Uma leitura agregada para apoiar conversas sobre aprendizagem, sem ranking e sem veredito."
2. **Nota de leitura** (`.reading-note`) — "Como ler estes dados", com o texto já existente sobre limiar e anonimato.
3. **Cartão "Visão da escola"** — kicker `ACOMPANHAMENTO`; H2; grade de 3 métricas (turmas, matrículas, períodos) em `.metric-card`; barra de adesão quando houver ciclo aberto.
4. **Cartão "Períodos e resultados"** — kicker `CICLOS PUBLICADOS`; H2 "Períodos de escuta"; lista `.coord-list` com período + avaliações aninhadas e botão "Ver resultados"; nota de limiar ao pé.
5. **Colunas** — "Abrir um recorte" (dois painéis de filtro turma/disciplina com botão `.panel-submit`) e "Professores" (`.teacher-directory` com vínculos docentes da escola).
6. **Cartão "Avaliação da coordenação"** — kicker `INDICADOR AGREGADO`; valor em Fraunces 32 px + contexto "média · N respostas · últimos 12 meses".
7. **Cartão "Comunicação"** — kicker `COMUNICAÇÃO`; dois botões secundários.

> Dados: usa apenas o contexto existente (`classrooms`, `evaluation_periods`, `coordinator_metrics`). O diretório de professores pode usar `TeachingAssignment` já disponível na gestão; se não estiver no contexto, o cartão entra na fase 2B, sem alterar views na primeira entrega.

### 10.2 Painel (professor)

1. Eyebrow `ESCUTA PUBLICADA`; H1 "Painel"; lede com o nome da pessoa.
2. Nota "Como ler estes dados".
3. Cartão "Minhas turmas e disciplinas" (`.safe-list`, status "participação suficiente" quando houver recorte liberado).
4. Cartão "Minhas avaliações" (`.coord-list` com botão "Ver resultado").
5. Cartão "Avaliação da coordenação" (indicador agregado).
6. Cartão "Devolutivas pedagógicas" com ação.

### 10.3 Painel (aluno)

1. Eyebrow `UMA ESCUTA COM CUIDADO`; H1 "Painel"; lede.
2. Cartão prioritário "Avaliações de professores" com `border-top: 3px solid var(--deep)` e botão primário "Responder".
3. Cartão "Minhas turmas".
4. Cartão "Avaliar a coordenação" (disponibilidade em 90 dias).
5. Cartão "Avaliações gerais" (média da escola).
6. Cartão "Avisos da escola".

### 10.4 Gestão escolar (usuários e estrutura)

Unifica as referências `GestaoUsuarios*` e `EstruturaEscola*`:

- **Pilha de cartões** (`.structure-card-stack`, gap 22 px) para Turmas, Disciplinas e Vínculos. Cada cartão: H2 `clamp(28px,3vw,36px)`, ajuda 12 px, busca à direita (`min(360px, 36vw)`), botão secundário "Adicionar", lista com filetes e "Remover" em botão de texto, formulário de criação recolhível em bloco `#fbfaf6`.
- **Cartão de contas** com cabeçalho (H2 + ajuda), ações "Adicionar usuário" (primário) e "Exportar lista CSV" (secundário), aviso mostarda de senhas provisórias, painel de filtros em `--pale`, contagem de resultados, tabela com cabeçalho `--pale` e pílulas de status, ações de texto à direita.
- A tabela precisa de `min-width: 1080px` e rolagem horizontal dentro do cartão; no mobile, o cartão reduz o padding para 22 × 18 px.

### 10.5 Resultados da avaliação

Corresponde ao miolo de `Painel1.png` (grade de dimensões):

- Cartão de resumo: contagem de respostas em 32 px + ações PDF/CSV.
- Cartão "Resultados por pergunta": uma `.dimension-card` por pergunta liberada, com média 24 px, barra de 9 px e histograma de 5 colunas; perguntas não liberadas viram `.threshold-note` dentro da grade (ocupando a coluna inteira).
- Cartão "Comentários moderados": `.comment-list` com aspas mostarda em Fraunces, ações "Aprovar"/"Ocultar" em botões (primário/secundário) para coordenação.
- Cartão "Coordenação · últimos 12 meses".

Mudança de contexto necessária: `distribution` preenchida 1–5 + `max` (ver §2.3).

### 10.6 Devolutivas

- Lista em grade de 1 coluna com `gap: 20 px`; cada item é `.feedback-card` com kicker do período, H3 com o nome da pessoa, pílula de status, bloco de pontos, bloco de resposta em `--pale` e ações de texto.
- O formulário de nova devolutiva segue o layout do legado: seleção de período, seleção de professor, textarea grande e botão de largura total com `↗`.

### 10.7 Avaliação do professor (aluno)

Página de maior impacto sensorial, espelhando `ModeloQuestionario1.png`:

- Contexto (disciplina · turma · período) em 12 px `--muted`.
- Nota "Escuta com cuidado" em `.reading-note` com link para como funciona.
- Cartão de questionário (`.questionnaire-card`, sombra `11px 12px 0`).
- Cada pergunta: `fieldset.question-field` com `legend` serifado 20 px, cinco `.scale-option` (1–5), dica inferior com os dois extremos, e opção "Não se aplica" como sexto controle discreto (botão de texto).
- Dois textos livres (`textarea` 116 px) com ajuda "Não se identifique nem cite colegas".
- Botão "Enviar avaliação ↗" e link de retorno.

---

## 11. Arquitetura de implementação

### 11.1 Arquivos

| Arquivo | Ação | Observação |
|---|---|---|
| `static/css/workspace.css` | **Reescrever** (mantendo o nome) | Toda a nova camada, com seletores prefixados `.internal-app`; organizado em 19 seções na ordem de §11.2 |
| `templates/accounts/internal_base.html` | Ajustar | Nova estrutura do cabeçalho (eyebrow/H1/lede/divisória), versão do CSS, grupos do menu |
| `templates/accounts/_internal_nav.html` | Ajustar | Grupos, `aria-current`, rótulos |
| `templates/accounts/*.html` (internos) | Reestruturar | Cada template recebe `block eyebrow`, `block lede`, cartões e componentes |
| `accounts/evaluation_metrics.py` | Ajuste mínimo | Distribuição 1–5 + `max` |
| `accounts/tests.py` | Ajuste pontual | Só se algum texto estrutural mudar; `<h1>Painel</h1>`, `id="avaliacoes"` e rótulos do menu são preservados |

Nenhum arquivo de `app.css`, `input.css`, landing ou autenticação é tocado.

### 11.2 Ordem interna do CSS

1. Escopo e tokens locais (`.internal-app { --card-line: #e5dfd4; --card-shadow: 10px 11px 0 rgba(220,232,212,.8); }`)
2. Reset local e foco
3. Layout do aplicativo
4. Menu lateral (4 blocos + estados)
5. Cabeçalho de página
6. Tipografia interna
7. Botões e links
8. Cartões
9. Formulários
10. Filtros e busca
11. Tabelas e pílulas
12. Listas
13. Métricas e gráficos
14. Escala de avaliação
15. Devolutivas e thread
16. Destaques, avisos e estados
17. Perfil, credenciais e perigo
18. Responsivo (860, 820, 760, 700, 680, 420)
19. `prefers-reduced-motion`

### 11.3 Convenções

- Todo seletor começa por `.internal-app` (exceção: variáveis em `:root` do próprio arquivo, se necessário).
- Componentes novos usam os nomes do legado; componentes existentes (`workspace-section`, `dashboard-grid`, `management-list`) são reestilizados em vez de renomeados — reduz o risco de deixar markup sem estilo.
- Sem `!important`, exceto os casos já herdados do legado em cartões de filtro (`margin: 0 !important`).
- Sem cores literais novas além das dez da paleta e das cores funcionais do §5.2.
- Comentários de seção em português, curtos, no mesmo padrão do arquivo atual.

---

## 12. Fases de execução

| Fase | Entrega | Arquivos | Critério de aceite |
|---|---|---|---|
| **F0** | Estrutura: tokens, layout, menu lateral, cabeçalho | `workspace.css` (seções 1–5), `internal_base.html`, `_internal_nav.html` | Todas as páginas internas abrem com o novo cabeçalho; menu com 4 blocos e estado ativo mostarda; teste do painel continua passando |
| **F1** | Primitivos: botões, cartões, formulários, listas, tabelas, pílulas, destaques | `workspace.css` (seções 6–12) | Nenhuma página com estilo "quebrado"; foco visível em todos os controles |
| **F2** | Coordenação: painel, gestão escolar, resultados, devolutivas, avisos | 6 templates + `evaluation_metrics.py` | Comparação lado a lado com `Painel1/2`, `GestaoUsuarios1/2`, `EstruturaEscola1/2`, `Devolutivas1/2` |
| **F3** | Professor e aluno: painéis, questionário com escala, coordenação, avisos | 5 templates | Escala 1–5 idêntica a `ModeloQuestionario1/2`; teclado funcional |
| **F4** | Conta: perfil, senha, convite, credencial, dados e exclusão da escola | 5 templates | Estados de perigo e credencial legíveis; nenhum texto funcional alterado |
| **F5** | Responsivo, acessibilidade e limpeza | `workspace.css` (seções 18–19) + revisão geral | Checklist §14 completo; nenhum scroll horizontal em 360 px |

Cada fase é independente e pode ser publicada sozinha (sem deploy — publicação exige autorização).

---

## 13. Validação

### 13.1 Automática

```powershell
python manage.py check --settings=config.settings.local
$env:EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
python manage.py test --noinput --settings=config.settings.local
```

Testes sensíveis a markup que precisam continuar verdes:

- `'<h1>Painel</h1>'`
- `'id="avaliacoes"'`
- rótulos "Gestão escolar", "Meus resultados", "Avaliações"
- `href="…/conta/painel/" aria-label="TRILHA — ir ao painel interno"`

### 13.2 Visual

Comparação em três larguras (1440, 1024, 390) para cada página das fases F2–F4, usando os pares de captura como referência. Pontos de checagem: posição do traço mostarda, tamanho do H1, sombra dos cartões, altura das barras, cor do histograma, alinhamento do cabeçalho da tabela.

Verificação manual em servidor local cobriu telas representativas de coordenação e
estudante. Não há registro de comparação sistemática em todas as larguras previstas nem
de auditoria formal de acessibilidade; esses itens permanecem pendentes.

### 13.3 Manual

- Navegação só com teclado em todas as páginas.
- Zoom de 200% sem perda de conteúdo.
- Leitor de tela: menu com `aria-current`, histogramas com rótulo, tabela com cabeçalhos.
- `prefers-reduced-motion` ativo sem deslocamentos.

Auditoria hospedada em 03/12/2026: Render confirmou o serviço em estado `live` e a
interface interna foi inspecionada nos três perfis. Na coordenação foram verificados
painel, gestão escolar, formulário de período (GET), resultados, dados e tela de exclusão
da escola (sem confirmar), devolutivas, gestão de avisos, convite, perfil e troca de
senha. No professor: painel, resultados próprios, devolutivas, inclusão de aluno e
perfil. No aluno: painel, questionário docente, avaliação da coordenação, lista de seis
avisos e perfil. O aluno sintético reservado abriu os dois formulários; nenhum foi
submetido. Nenhum convite, aviso ou perfil foi alterado, aviso individual foi aberto ou
exclusão confirmada. Os resultados agregados exibiram seis respostas/notas.

Resultado automático deste ciclo: `python manage.py check --settings=config.settings.local`
aprovado; os cinco testes focais do seed e a suíte completa
`python manage.py test --noinput --settings=config.settings.local` aprovados, **47
testes**. O reset autorizado no Supabase Trilha exclusivo para testes confirmou 33
tabelas públicas com dados e nenhuma vazia; 14 usuários sintéticos, seis avaliações
docentes com seis respostas cada e seis notas agregadas. Um sétimo aluno permanece sem
participação e sem controle de 90 dias, permitindo demonstrar os formulários sem reduzir
o limiar. Schema e histórico de migrations foram preservados, nenhuma migration está
pendente e nenhum email foi enviado. O indicador geral da escola apareceu como insuficiente
durante o período aberto, apesar dos resultados docentes liberados; validar se a regra
pretendida é aguardar o encerramento do período.

---

## 14. Checklist de aceite

- [x] Paleta restrita aos tokens definidos e às cores funcionais documentadas
- [x] Fraunces em títulos e números de destaque; Manrope na interface
- [x] H1 entre 48 e 72 px em desktop, com `-.047em`
- [x] Eyebrow com traço mostarda nos templates internos
- [x] Cartões com canto vivo e sombra plana deslocada
- [x] Sombras sem desfoque; raios maiores limitados a elementos arredondados específicos (avatar e pílulas)
- [x] Menu lateral com 4 blocos e item ativo em `--pale` + traço mostarda
- [x] Menu horizontal do legado **não** implementado
- [x] Barra "Trocar senha / Sair" do conteúdo **não** implementada
- [x] Tabela de usuários com cabeçalho `--pale` e pílulas de status
- [x] Resultados com grade de dimensões e histograma mostarda de 5 colunas
- [x] Escala 1–5 com botões de 54 px e estado selecionado
- [x] Telas sem mocks de produção; seed sintético separado, com limiar de divulgação preservado
- [ ] Mobile 360 px sem rolagem horizontal — falta medição final sistemática
- [ ] Foco, contraste AA e `aria` — falta validação formal com teclado e leitor de tela
- [x] Landing, autenticação e cadastro fora do diff desta interface
- [x] `check` e suíte completa passando (47 testes)

---

## 15. Riscos e mitigação

| Risco | Impacto | Mitigação |
|---|---|---|
| Testes verificam markup | Falha falsa | Preservar `<h1>Painel</h1>`, `id="avaliacoes"` e rótulos; ajustar teste só com justificativa |
| Sombras em excesso deixam a tela pesada | Perda de legibilidade | Cartões aninhados sem sombra; no máximo 3 sombras visíveis por tela |
| Histograma sem zero-fill desenha 2–3 colunas | Visual inconsistente | `evaluation_metrics()` agora entrega a distribuição completa de 1 a 5; validar a leitura visual quando houver resultados publicados |
| Menu com 8 itens e grupos fica alto | Rolagem no menu | Rolagem interna + altura mínima 40 px + grupos recolhíveis se necessário |
| Reescrita do CSS remover estilo usado por template esquecido | Página "quebrada" | Varredura de classes: cruzar classes do CSS com classes nos templates antes de remover |
| Escopo escorregar para a landing/autenticação | Risco desnecessário | Congelamento explícito em §2.2 |
| Duplicação de `--mustard` como texto pequeno | Contraste abaixo de AA | Mostarda apenas em grafismo e foco |

---

## 16. Próximos passos

1. Concluir a medição responsiva em 360 px e a validação formal de acessibilidade listadas no checklist.
2. Solicitar autorização operacional antes de publicar: um push para `master` aciona o deploy automático do Render neste projeto.
3. Após publicação autorizada, confirmar o commit ativo e repetir a verificação visual hospedada nos três perfis.
4. Para fluxos dependentes de registros, usar o Supabase Trilha dedicado a dados sintéticos; o reset deve ser feito apenas com `seed_synthetic_data --reset-all --confirm-project-ref jgslsdtuzocjldwxnztw`, que preserva schema e `django_migrations`.

---

## Anexo A — Tokens e escopo CSS

```css
.internal-app {
  /* Tokens globais herdados de app.css: --cream, --sand, --deep, --dark,
     --pale, --sage, --mustard, --muted, --line, --white, --serif, --sans */
  --card-line: #e5dfd4;
  --card-shadow: 10px 11px 0 rgba(220, 232, 212, .8);
  --card-shadow-strong: 11px 12px 0 rgba(220, 232, 212, .85);
  --sidebar-width: clamp(232px, 19vw, 272px);
  --gutter: clamp(18px, 2.2vw, 30px);
  --page-pad: clamp(16px, 2vw, 28px);
  --content-max: 1120px;
}
```

## Anexo B — Trechos de referência (portar com prefixo `.internal-app`)

```css
/* Cartão editorial */
.panel-card {
  width: 100%;
  margin-top: 28px;
  box-shadow: var(--card-shadow);
}
.panel-card:first-of-type { margin-top: 0; }
.panel-card-heading { padding-bottom: 17px; border-bottom: 1px solid var(--line); }
.panel-card-heading h2 { margin: 0; font-size: clamp(30px, 3vw, 40px); }

/* Grade de dimensões */
.dimension-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
.dimension-card { padding: 18px; border: 1px solid var(--line); background: var(--white); }
.dimension-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.dimension-head h3 { margin: 0; color: var(--dark); font-size: 14px; font-weight: 700; }
.dimension-head strong { color: var(--deep); font-size: 24px; }
.dimension-track { height: 9px; margin-top: 7px; overflow: hidden; background: var(--line); }
.dimension-track span { display: block; height: 100%; background: var(--deep); }
.histogram { display: flex; align-items: end; gap: 6px; height: 98px; margin-top: 20px; padding-top: 8px; border-bottom: 1px solid var(--line); }
.histogram-column { display: flex; flex: 1; height: 100%; flex-direction: column; align-items: center; justify-content: end; gap: 6px; }
.histogram-bar { display: block; width: 100%; min-height: 2px; background: var(--mustard); }
.histogram-column small { color: var(--muted); font-size: 10px; }

/* Pílulas */
.status-pill { display: inline-block; flex: 0 0 auto; padding: 6px 8px; color: var(--deep); background: var(--pale); font-size: 9px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
.user-status-badge { display: inline-flex; align-items: center; min-height: 25px; padding: 3px 8px; border-radius: 20px; font-size: 10px; font-weight: 700; white-space: nowrap; }
.user-status-badge.is-active { color: #315b45; background: #e6f0e5; }
.user-status-badge.is-inactive { color: #76503b; background: #f3e8dd; }

/* Escala */
.scale-options { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 8px; }
.scale-option { position: relative; display: grid; min-height: 54px; place-items: center; border: 1px solid var(--line); color: var(--deep); background: var(--white); font-size: 16px; font-weight: 700; cursor: pointer; }
.scale-option input { position: absolute; width: 1px !important; min-height: 1px !important; opacity: 0; }
.scale-option:has(input:checked) { border-color: var(--deep); background: var(--pale); box-shadow: inset 0 -3px 0 var(--deep); }
.scale-option:focus-within { outline: 3px solid var(--mustard); outline-offset: 4px; }
```

## Anexo C — Mapa de evidência (captura → componente)

| Captura | Componentes a reproduzir |
|---|---|
| `Painel1/2` | Cabeçalho editorial, nota de leitura, cartão de panorama, grade de dimensões, histograma, painéis de filtro, diretório de professores |
| `GestaoUsuarios1/2` | Cabeçalho de cartão com duas ações, aviso mostarda, painel de filtros, tabela com cabeçalho claro, pílulas, ações de texto |
| `EstruturaEscola1/2` | Pilha de cartões de estrutura, busca + botão "Adicionar", listas com "Remover" |
| `Questionario1/2` | Cartão de criação, lista de modelos com ações de texto, botão de largura total |
| `ModeloQuestionario1/2` | Nota "Escuta com cuidado", blocos de pergunta, escala 1–5, dicas, textareas |
| `Moderacao1/2` | Cartão único com estado vazio em faixa verde-clara |
| `Devolutivas1/2` | Formulário de devolutiva, cartões com pílula de status, bloco de resposta em verde-claro |

## Anexo D — Dicionário de classes

| Classe | Origem | Papel |
|---|---|---|
| `internal-app` | atual | Escopo raiz |
| `internal-sidebar`, `internal-account`, `internal-navigation`, `internal-logout` | atual | Menu lateral |
| `internal-page-header`, `page-eyebrow`, `page-lede` | novo | Cabeçalho editorial |
| `panel-card`, `panel-card-heading`, `panel-columns`, `panel-filter-card`, `panel-submit` | legado | Cartões e filtros do painel |
| `dimension-grid`, `dimension-card`, `dimension-head`, `dimension-track`, `histogram` | legado | Gráficos |
| `metric-grid`, `metric-card`, `bar-chart`, `bar-track` | legado | Métricas |
| `structure-card`, `structure-list`, `structure-search`, `structure-create-form` | legado | Gestão escolar |
| `user-filter-panel`, `user-table`, `user-status-badge`, `user-actions` | legado | Lista de usuários |
| `feedback-card`, `feedback-label`, `feedback-response`, `status-pill` | legado | Devolutivas |
| `question-field`, `scale-options`, `scale-option`, `scale-hint` | legado | Questionário |
| `reading-note`, `safe-message`, `threshold-note`, `empty-state` | legado/atual | Estados e avisos |
| `text-button`, `danger-button`, `button-secondary` | legado | Ações secundárias |
