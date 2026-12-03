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

O TRILHA é uma plataforma web em desenvolvimento para apoiar a escuta pedagógica. Alunos avaliam professores e a coordenação; professores e coordenação consultam informações agregadas adequadas às suas funções.

## Acesso online

**Hospedagem Render:** [abrir a área interna do TRILHA](https://trilhaatual.onrender.com/conta/painel/).

A área interna requer uma conta ativa. Se ainda não estiver autenticado, o sistema direciona para a tela de entrada. A coordenação inicia o cadastro da escola e convida professores e alunos; quem recebe convite ativa a conta pelo link enviado por email. A recuperação de senha está disponível na tela de entrada.

O endereço acima foi informado pela equipe do projeto. A disponibilidade e a versão atualmente publicada devem ser confirmadas no próprio ambiente; a publicação pode não refletir as alterações mais recentes do código.

## Estado atual do projeto

O repositório contém uma aplicação Django funcional em desenvolvimento. O código inclui os principais fluxos de gestão escolar, avaliação anônima, comunicação e relatórios. Isso não significa que todos estejam validados em produção nem que o produto esteja pronto para adoção ampla.

## O que já existe no código

- Cadastro e autenticação por perfil, convites, ativação de conta, redefinição de senha e credencial provisória com troca obrigatória.
- Gestão de turmas, disciplinas e vínculos de ensino pela coordenação; professores incluem alunos somente em turmas sob sua responsabilidade.
- Ciclos de avaliação de professores e avaliação da coordenação. Participação e conteúdo das respostas são armazenados separadamente.
- Resultados agregados a partir de cinco respostas, comentários sujeitos à moderação e exportações por avaliação em PDF e CSV.
- Painéis para os três perfis, devolutivas privadas entre coordenação e professor e avisos direcionados a alunos, com registro de leitura.
- Email de convite e notificações de comunicação. Existe também um comando para lembretes, mas ele ainda não está configurado como tarefa agendada no Render.

## Próximos passos

Antes de considerar a primeira versão concluída, priorizar: validar os fluxos no ambiente hospedado; agendar e testar os lembretes; completar a visão institucional da coordenação (participação, filtros e comparação entre períodos); e fechar a gestão administrativa de contas conforme as permissões planejadas. A decisão sobre RLS no Supabase também deve ser revisada antes de qualquer acesso direto ao banco pelo navegador.

Gráficos e análises avançadas podem evoluir depois. Rankings automáticos e previsões não são prioridade para o escopo inicial. O escopo, as regras e as pendências estão consolidados no [guia geral](docs/GUIA_GERAL.md).

## Instalação e execução local

Instruções para Windows PowerShell; a versão esperada do Python é 3.12. **A aplicação local usa PostgreSQL no Supabase Trilha configurado em `DATABASE_URL`, que é o banco de produção — não é um banco local descartável.** Use apenas dados sintéticos e consulte o [guia geral](docs/GUIA_GERAL.md) antes de rodar testes ou migrations.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.local.example .env }
```

Edite `.env` localmente: preencha `DJANGO_SECRET_KEY` e `DATABASE_URL` do projeto Supabase Trilha autorizado. Não copie valores secretos para o Git, documentação, chat ou logs. Para evitar envio real de email no ambiente local, defina em `.env`:

```dotenv
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

Sem essa substituição, o ambiente local pode usar a API real do Brevo quando as credenciais estiverem configuradas.

Depois, execute:

```powershell
python manage.py check --settings=config.settings.local
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/`. O servidor de desenvolvimento não publica alterações na hospedagem. Os procedimentos de testes, migrations e operação do Render estão no [guia geral](docs/GUIA_GERAL.md).

As tabelas de negócio são agrupadas por nomes físicos em português via migrations Django. O seed sintético é restrito ao banco temporário de testes e não deve ser executado em produção; veja o [guia geral](docs/GUIA_GERAL.md).

## Tecnologias

Python 3.12, Django 5.2, PostgreSQL, templates Django, HTML, CSS e JavaScript. A aplicação hospedada usa Gunicorn e WhiteNoise no Render; o envio transacional é integrado à API do Brevo.

## Documentação

- [`docs/GUIA_GERAL.md`](docs/GUIA_GERAL.md): referência central de produto, regras, banco, operação, segurança e interface.
- [`docs/AGENTE.md`](docs/AGENTE.md): fluxo de trabalho e limites do repositório.

## Pessoas desenvolvedoras

- Eduardo Vieira Roque
- Gustavo Costa Trindade
- Guilherme Vilares
- Diogo Ferrata
- Aron Maesta
