# TRILHA — escuta que vira caminho

<p align="center">
  <img src="static/img/logo-completo.png" alt="Marca TRILHA" width="320">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Em%20desenvolvimento-E6A447?style=flat-square" alt="Status: em desenvolvimento">
  <img src="https://img.shields.io/badge/Idioma-Portugu%C3%AAs%20(Brasil)-216B58?style=flat-square" alt="Idioma: Português do Brasil">
  <img src="https://img.shields.io/badge/Proposta-Escuta%20pedag%C3%B3gica-243A31?style=flat-square" alt="Proposta: escuta pedagógica">
</p>

<p align="center">
  <img src="static/img/escuta-coletiva.jpg" alt="Professor e estudantes em uma sala de aula" width="900">
</p>

<p align="center"><sub>Imagem ilustrativa — foto de <a href="https://unsplash.com/@heyquilia">Quilia</a>, via <a href="https://unsplash.com/photos/zFSo6bnZJTw">Unsplash</a>. Não é uma captura da plataforma.</sub></p>

> Sua experiência pode melhorar a próxima aula.

## Índice

- [Sobre o TRILHA](#sobre-o-trilha)
- [Acesso online](#acesso-online)
- [Estado atual do projeto](#estado-atual-do-projeto)
- [O que já existe no código](#o-que-já-existe-no-código)
- [Próximos passos](#próximos-passos)
- [Instalação e execução local](#instalação-e-execução-local)
- [Tecnologias](#tecnologias)
- [Documentação](#documentação)
- [Pessoas desenvolvedoras](#pessoas-desenvolvedoras)

## Sobre o TRILHA

O TRILHA é uma plataforma web em desenvolvimento para apoiar a escuta pedagógica.
Alunos avaliam professores e a coordenação; professores e coordenação consultam
informações agregadas adequadas às suas funções.

## Acesso online

**Hospedagem Render:** [abrir a área interna do TRILHA](https://trilhaatual.onrender.com/conta/painel/).

A área interna requer uma conta ativa. Se ainda não estiver autenticado, o sistema
direciona para a tela de entrada. A coordenação inicia o cadastro da escola e convida
professores e alunos; quem recebe convite ativa a conta pelo link enviado por email.
A recuperação de senha está disponível na tela de entrada.

O endereço acima foi informado pela equipe do projeto. A disponibilidade e a versão
publicada devem ser confirmadas no próprio ambiente; a publicação pode não refletir
as alterações mais recentes do código.

## Estado atual do projeto

O repositório contém uma aplicação Django funcional em desenvolvimento. O código
inclui os principais fluxos de gestão escolar, avaliação anônima, comunicação e
relatórios. Isso não significa que todos estejam validados em produção nem que o
produto esteja pronto para adoção ampla.

A identidade visual atualizada está publicada na área interna, mantendo rotas,
permissões e menu lateral. Em 03/12/2026, o Render confirmou o deploy como `live`; a
auditoria navegou as telas dos três perfis sem enviar formulários ou alterar registros.
Com autorização, o Supabase Trilha de testes foi repopulado: 33 tabelas públicas com
dados sintéticos; 14 usuários; seis respostas por cada avaliação docente e seis notas da
coordenação. Schema e histórico de migrations foram preservados e nenhuma migration está
pendente.

Em 04/12/2026 a área interna foi reorganizada por perfil, seguindo
`docs/PLANO_ALTERACOES.md`: o administrador passou a ter Painel, Escolas, Cadastros e
Modo demonstrativo (Notas das escolas é aberta pelo painel e pela lista de escolas);
a coordenação ficou com Painel, Usuários, Estrutura,
Questionário, Ciclos, Lembretes, Resultados e relatórios, Moderação, Devolutivas e
Avisos; o professor com Painel, Devolutivas e Incluir aluno; e o aluno com Avaliações,
Avaliar coordenação e Avisos. Perfil e Escola ficam no card de conta. A mesma rodada
unificou a interface visual do sistema interno (layout centralizado, card de conta
retangular sem sombra verde, listas com rolagem, diálogos para formulários, olho de
senha em todos os campos, uso mais forte da paleta, avisos padronizados de sucesso e
erro e páginas 403, 404 e 500 com a identidade TRILHA). O `check` e a suíte completa
passaram (57 testes).

## O que já existe no código

- Cadastro e autenticação por perfil, convites, ativação de conta, redefinição de
  senha e credencial provisória com troca obrigatória.
- Gestão de turmas, disciplinas e vínculos de ensino pela coordenação; professores
  incluem alunos somente em turmas sob sua responsabilidade.
- Ciclos de avaliação de professores e avaliação da coordenação. Participação e
  conteúdo das respostas são armazenados separadamente.
- Resultados agregados a partir de cinco respostas, comentários sujeitos à moderação
  e exportações por avaliação em PDF e CSV.
- Painéis para os três perfis, devolutivas privadas entre coordenação e professor e
  avisos direcionados a alunos, com registro de leitura.
- Painel administrativo com moderação de cadastros, detalhe por escola (responsável,
  estrutura e indicadores), ativação/desativação, remoção operacional, notas agregadas
  e modo demonstrativo que entra de fato na conta escolhida, com todas as ações
  liberadas, além da troca rápida de conta durante a apresentação.
- Gestão completa de usuários, turmas, disciplinas, vínculos, ciclos, convites,
  lembretes, avisos e perguntas, com validação de duplicidade e confirmação de ações
  destrutivas.
- Email de convite e notificações de comunicação, com template HTML da TRILHA. O cron
  `trilha-lembretes` do `render.yaml` executa o comando de lembretes diariamente às
  11h UTC, respeitando a configuração de cada escola.

## Próximos passos

Antes de considerar a primeira versão concluída, ainda é necessário validar
acessibilidade e mobile em 360 px, revisar a visão institucional da coordenação
(participação, filtros e comparação entre ciclos) e testar o cron de lembretes no
Render com as credenciais reais. O alerta crítico de RLS no Supabase precisa de
políticas definidas e testadas antes de qualquer acesso direto pelo navegador. O
Supabase Trilha configurado é exclusivo para testes e dados sintéticos.
`seed_synthetic_data` pode repor esse banco com `--reset-all` e a confirmação explícita
da referência do projeto; apaga linhas das tabelas geridas pelo Django, mas preserva o
schema e o histórico de migrations. Não use esse modo em outra base. `seed_auth` não
faz reset completo e não substitui o seed sintético.

Gráficos e análises avançadas podem evoluir depois. Rankings automáticos e previsões
não são prioridade para o escopo inicial.

## Instalação e execução local

Instruções para Windows PowerShell; a versão esperada do Python é 3.12.
**A aplicação local usa PostgreSQL no Supabase Trilha configurado em `DATABASE_URL`,
dedicado a testes e dados sintéticos/temporários — não é produção.** Consulte o
[guia técnico](docs/GUIA_TECNICO.md) antes de rodar testes, seeds ou migrations; o seed
de reset total apaga os registros existentes das tabelas Django antes de repopular.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.local.example .env }
