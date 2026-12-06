# TRILHA — escuta que vira caminho

<p align="center">
  <img src="static/img/logo-completo.png" alt="Marca TRILHA" width="320">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Em%20desenvolvimento-E6A447?style=flat-square" alt="Status: em desenvolvimento">
  <img src="https://img.shields.io/badge/Plataforma-Web%20responsiva-216B58?style=flat-square" alt="Plataforma web responsiva">
  <img src="https://img.shields.io/badge/Foco-Escuta%20pedag%C3%B3gica-243A31?style=flat-square" alt="Foco em escuta pedagógica">
</p>

<p align="center">
  <img src="static/img/escuta-coletiva.jpg" alt="Professor e estudantes em uma sala de aula" width="900">
</p>

<p align="center"><sub>Imagem ilustrativa — foto de <a href="https://unsplash.com/@heyquilia">Quilia</a>, via <a href="https://unsplash.com/photos/zFSo6bnZJTw">Unsplash</a>. Não é uma captura da plataforma.</sub></p>

> Sua experiência pode melhorar a próxima aula.

O TRILHA é uma plataforma web de escuta pedagógica. Estudantes avaliam professores e a coordenação; professores e coordenação consultam informações agregadas adequadas ao seu papel, para apoiar conversas sobre aprendizagem sem transformar os dados em ranking ou veredito.

A proposta é simples: transformar a escuta em um ciclo contínuo. A coordenação organiza uma rodada de avaliação, os estudantes respondem com segurança, os resultados só aparecem quando há respostas suficientes para preservar o anonimato e, a partir daí, a escola conversa sobre o que melhorar.

## Acesso online

- Aplicação: https://trilhaatual.onrender.com
- Área interna (após o login): https://trilhaatual.onrender.com/conta/painel/

A versão publicada roda em um serviço gratuito que pode hibernar quando fica algum tempo sem visitas. Por isso, a primeira página após um período de inatividade pode levar alguns segundos para abrir; as seguintes são rápidas.

## Como funciona

O TRILHA organiza a escuta em quatro momentos:

1. **A escola prepara a rodada.** A coordenação cria um ciclo de avaliação com período, perguntas e participantes, e o sistema calcula os lembretes de abertura e encerramento.
2. **O estudante responde.** Cada aluno avalia os professores das suas turmas em uma escala de 1 a 5, com a opção “Não se aplica” e um comentário opcional. A participação é registrada, mas as respostas não ficam ligadas a ela.
3. **A escola lê o conjunto.** Resultados, perguntas, comentários, filtros e exportações só são liberados a partir de cinco respostas. Abaixo disso, o sistema oculta o dado e explica o motivo.
4. **A conversa continua.** A coordenação modera comentários, registra devolutivas com cada professor e publica avisos. O que foi escutado vira plano de ação, não nota de ranking.

Três princípios sustentam o produto: **anonimato por desenho**, **divulgação responsável** e **conversa pedagógica**.

## Para quem é

| Perfil | O que faz no TRILHA |
| --- | --- |
| **Aluno** | Responde às avaliações das próprias matrículas, lê avisos e acompanha os indicadores liberados |
| **Professor** | Consulta os próprios resultados agregados, conversa por devolutivas e inclui alunos nas turmas sob sua responsabilidade |
| **Coordenação** | Administra a escola, usuários, turmas, ciclos, questionários, lembretes, moderação, devolutivas, avisos e resultados |
| **Administrador** | Analisa cadastros de escolas, ativa ou desativa acessos e conduz apresentações no modo demonstrativo |

## Regras de privacidade

- Nenhum indicador é exibido com menos de **cinco respostas**.
- Respostas, comentários e participações não têm vínculo relacional entre si.
- Nenhuma tela mostra quem respondeu ou quem deixou de responder.
- Comentários passam por moderação antes de chegar ao professor.
- Comparações só acontecem entre ciclos equivalentes e encerrados.
- Não há ranking de professores, de turmas ou de escolas.

O anonimato não é absoluto: turmas pequenas, respostas muito específicas ou textos livres ainda podem permitir inferência. Por isso, o produto combina o limiar de respostas, a separação dos dados e a moderação. As orientações completas estão em [Privacidade e anonimato](docs/PRIVACIDADE_E_ANONIMATO.md).

## Documentação

| Documento | Para quem | Conteúdo |
| --- | --- | --- |
| [Visão do produto](docs/GUIA_PRODUTO.md) | Todos | Problema, proposta, princípios e limites |
| [Guia do aluno](docs/GUIA_DO_ALUNO.md) | Estudantes | Como responder e acompanhar avisos |
| [Guia do professor](docs/GUIA_DO_PROFESSOR.md) | Professores | Resultados, devolutivas e turmas |
| [Guia da coordenação](docs/GUIA_DA_COORDENACAO.md) | Coordenação | Ciclos, pessoas, moderação e relatórios |
| [Guia do administrador](docs/GUIA_DO_ADMINISTRADOR.md) | Administração | Cadastros, escolas e modo demonstrativo |
| [Privacidade e anonimato](docs/PRIVACIDADE_E_ANONIMATO.md) | Todos | O que é protegido e como |
| [Perguntas frequentes](docs/PERGUNTAS_FREQUENTES.md) | Todos | Dúvidas comuns em linguagem simples |
| [Emails da TRILHA](docs/GUIA_EMAILS.md) | Equipe técnica | Cada aviso, quando sai e para quem |

A documentação técnica detalhada — arquitetura, modelo de dados, operação e qualidade — fica no [Notion da equipe](https://app.notion.com/p/42c9a6467cfc81e88199f469377875d8), para não misturar o material de uso com o material de manutenção.

## Modelo de dados

O [DER da versão básica](docs/DER_VersaoBasica.jpg) apresenta as entidades centrais da escuta; o [DER da versão completa](docs/DER_VersaoCompleta.png) detalha as áreas de escola, avaliação, comunicação e a infraestrutura do Django. As duas versões foram conferidas com o banco em uso e estão disponíveis também no quadro do Miro da equipe.

## Estado atual (06/12/2026)

- Fluxos de cadastro e aprovação de escola, gestão escolar, ciclos e questionários, avaliação docente e da coordenação, moderação, devolutivas, avisos, lembretes, resultados e exportações implementados.
- Interface interna em creme, branco, verde profundo e dourado, com listas pesquisáveis, foco visível e navegação por teclado.
- Banco PostgreSQL no Supabase, com RLS habilitado e acesso apenas pelo backend.
- Envio transacional pela API do Brevo, com registro de entregas por email e 19 avisos transacionais cobrindo as ações importantes de cada perfil (ver [Emails da TRILHA](docs/EMAILS.md)).
- 86 testes automatizados aprovados e verificação de configuração sem apontamentos.
- Auditorias de layout em 360 px e de acessibilidade sem ocorrências críticas.

**Próximos passos:** criar o cron diário de lembretes no Render, validar a entrega real de emails em produção, revisar os textos com uma escola parceira, concluir a auditoria de acessibilidade com leitor de tela e publicar a política de privacidade institucional.

## Estrutura do repositório

```text
accounts/     domínio, views, formulários, métricas, email, comandos e testes
config/       configurações, URLs, WSGI e páginas de erro
templates/    landing, autenticação, área interna e emails
static/       CSS, JavaScript, imagens e fonte Tailwind
scripts/      captura e auditoria visual com Playwright
capturas/     histórico visual e material do Miro (não é fonte de código)
docs/         guias de uso, DERs e material de planejamento
```

## Dados de demonstração

As imagens e os exemplos deste repositório usam dados sintéticos, criados apenas para demonstração. O TRILHA não deve receber dados pessoais reais sem a validação da escola e a revisão da política de privacidade.

## Créditos

Projeto acadêmico do curso de Desenvolvimento de Sistemas do SENAI Morvan Figueiredo (SESI DEV4), orientado pelo professor Johnny Braga, com os integrantes Eduardo Vieira Roque, Gustavo Costa Trindade, Guilherme Vilares, Aron Maesta e Diogo Ferrata.

A foto da seção “A proposta” é de Vitaly Gariev (`@silverkblack`) na Unsplash, imagem `TB5HpfJf7mA`, salva em `static/img/proposta-estudantes-vitaly-gariev.jpg`, com atribuição visível na landing.
