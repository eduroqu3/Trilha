# Interface TRILHA

## Princípios

A landing page e a área interna são produtos visuais distintos. A landing page mantém a apresentação institucional; telas autenticadas priorizam leitura rápida, operação e dados úteis. Evite slogans, textos decorativos, grandes áreas vazias e componentes com o mesmo peso visual.

Use a largura disponível para tabelas, listas e indicadores. Organize cada página por título objetivo, ações prioritárias, métricas/contexto e conteúdo principal. Em telas menores, mantenha a ordem de leitura, permita rolagem horizontal de tabelas e não esconda as ações essenciais.

## Identidade e tokens

Use os PNGs existentes em `static/img/`; não distorça, recolora ou recrie a marca. A versão horizontal é padrão no cabeçalho; use o símbolo isolado no favicon e em contextos compactos. O shell interno pode ter cores e componentes próprios, mantendo os tokens da marca como referência.

| Token | Cor | Uso |
|---|---|---|
| `--cream` | `#FAF6EE` | fundos claros e texto sobre verde |
| `--sand` | `#F0E9DA` | superfícies alternadas da área pública |
| `--deep` | `#216B58` | identidade e ações principais |
| `--dark` | `#243A31` | texto principal |
| `--pale` | `#DCE8D4` | realces suaves |
| `--sage` | `#9DBBA1` | elementos secundários |
| `--mustard` | `#E6A447` | foco e acento, sem uso como fundo dominante |
| `--muted` | `#59685F` | texto de apoio |
| `--line` | `#D7D2C7` | divisórias |
| `--white` | `#FFFDF8` | superfícies elevadas |

## Área interna e navegação

A área autenticada usa shell e folha próprios (`templates/accounts/auth_base.html` e `static/css/workspace.css`), sem alterar a landing page. O cabeçalho fica fixo durante a rolagem e contém marca ligada ao painel (nunca à landing page), menu suspenso por perfil, ação persistente de voltar, menu de conta e saída por POST.

O menu deve expor apenas páginas permitidas ao perfil. Coordenação: painel, gestão escolar, períodos/resultados, devolutivas, avisos e convites. Professor: painel, turmas, avaliações, inclusão de estudantes nas próprias turmas e devolutivas. Estudante: painel, avaliações disponíveis, avaliação da coordenação e avisos. A conta oferece dados pessoais e troca de senha; para a coordenação criadora da escola, inclui “Minha escola”.

Use um título conciso por página. Métricas importantes ficam em cartões compactos; listas, tabelas e estados vazios devem facilitar comparação e próxima ação. Aplique hierarquia consistente entre título, seção, metadado e texto auxiliar. Mostre limiares de anonimato junto aos indicadores afetados e nunca invente ou exponha dados não autorizados.

## Ações, formulários e estados

Ações principais usam botões preenchidos em verde-escuro. Use botões secundários contornados em ações auxiliares; reserve links textuais para detalhes e navegação de menor destaque. Sair e voltar permanecem acessíveis no cabeçalho fixo.

Padronize campos, selects, áreas de texto, checkbox, radio, rótulos, mensagens de erro, avisos, foco, espaçamento e estados desabilitados em todas as telas internas. Erros devem aparecer junto ao campo e mensagens gerais devem usar regiões acessíveis. Superfícies de risco, como exclusão, precisam de aviso claro e ação visualmente distinta.

## Tipografia, composição e acessibilidade

Na landing page, Fraunces (400, itálico para ênfase) pode ser usada em títulos e citações; Manrope (400/500/600/700) em corpo, navegação e botões. A interface interna prioriza Manrope e tamanhos funcionais; não aplicar a tipografia display em menus e controles.

Cumprir WCAG AA, foco visível, skip link, navegação por teclado, rótulos associados, contraste suficiente e `prefers-reduced-motion`. Ícones decorativos usam `aria-hidden="true"`; botões somente com ícone recebem `aria-label`. Preferir HTML semântico, `<details>/<summary>` acessíveis para menus suspensos e tabelas com cabeçalhos.

## Tom

Use frases curtas, diretas e respeitosas. Explicações de privacidade, prazos e critérios são úteis quando ajudam a pessoa a agir; remova texto promocional ou repetido na área interna. Não prometa funções inexistentes, invente dados, classifique pessoas ou use linguagem de ranking/veredito.
