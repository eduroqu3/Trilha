# TRILHA — escuta que vira caminho

<p align="center">
  <img src="static/img/logo-completo.png" alt="Marca TRILHA" width="320">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Plataforma-Web%20responsiva-216B58?style=flat-square" alt="Plataforma web responsiva">
  <img src="https://img.shields.io/badge/Backend-Django%205.2-243A31?style=flat-square" alt="Backend em Django 5.2">
  <img src="https://img.shields.io/badge/Banco-PostgreSQL-E6A447?style=flat-square" alt="Banco PostgreSQL">
  <img src="https://img.shields.io/badge/Foco-Escuta%20pedag%C3%B3gica-216B58?style=flat-square" alt="Foco em escuta pedagógica">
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

O serviço roda em um plano gratuito que pode hibernar quando fica algum tempo sem visitas. A primeira página após um período de inatividade pode levar alguns segundos para abrir; as seguintes são rápidas.

## Como funciona

1. **A escola prepara a rodada.** A coordenação cria um ciclo de avaliação com período, perguntas e participantes, e comunica prazos e novidades pelos avisos da escola.
2. **O estudante responde.** Cada aluno avalia os professores das suas turmas em uma escala de 1 a 5, com a opção “Não se aplica” e um comentário opcional. A participação é registrada, mas as respostas não ficam ligadas a ela.
3. **A escola lê o conjunto.** Resultados, perguntas, comentários, filtros e exportações só são liberados a partir de cinco respostas. Abaixo disso, o sistema oculta o dado e explica o motivo.
4. **A conversa continua.** A coordenação modera comentários, registra devolutivas com cada professor e publica avisos. O que foi escutado vira plano de ação, não nota de ranking.

Três princípios sustentam o produto: **anonimato por desenho**, **divulgação responsável** e **conversa pedagógica**.

## Para quem é

| Perfil | O que faz no TRILHA | Guia |
| --- | --- | --- |
| **Aluno** | Responde às avaliações das próprias matrículas, lê avisos e acompanha os indicadores liberados | [Guia do aluno](docs/uso/guia-do-aluno.md) |
| **Professor** | Consulta os próprios resultados agregados, conversa por devolutivas e inclui alunos nas turmas sob sua responsabilidade | [Guia do professor](docs/uso/guia-do-professor.md) |
| **Coordenação** | Administra a escola, usuários, turmas, ciclos, questionários, moderação, devolutivas, avisos e resultados | [Guia da coordenação](docs/uso/guia-da-coordenacao.md) |
| **Administrador** | Analisa cadastros de escolas, ativa ou desativa acessos e conduz apresentações no modo demonstrativo | [Guia do administrador](docs/uso/guia-do-administrador.md) |

## Regras de privacidade

- Nenhum indicador é exibido com menos de **cinco respostas**.
- Respostas, comentários e participações não têm vínculo relacional entre si.
- Nenhuma tela mostra quem respondeu ou quem deixou de responder.
- Comentários passam por moderação antes de chegar ao professor.
- Comparações só acontecem entre ciclos equivalentes e encerrados.
- Não há ranking de professores, de turmas ou de escolas.

O anonimato não é absoluto: turmas pequenas, respostas muito específicas ou textos livres ainda podem permitir inferência. Por isso, o produto combina o limiar de respostas, a separação dos dados e a moderação. As orientações completas estão em [Privacidade e anonimato](docs/produto/privacidade-e-anonimato.md).

## Tecnologia

| Camada | Decisão |
| --- | --- |
| Aplicação | Django 5.2 com páginas renderizadas no servidor |
| Banco | PostgreSQL no Supabase, acessado apenas pelo backend, com RLS habilitado |
| Estáticos | CSS e JavaScript próprios, servidos pelo WhiteNoise |
| Email | API do Brevo, com registro idempotente de entregas |
| Servidor | Gunicorn, publicado como Web Service no Render |
| Qualidade | Suíte automatizada com o `TestCase` do Django, cobrindo todos os perfis |

O detalhamento está em [Arquitetura](docs/tecnico/arquitetura.md) e [Modelo de dados](docs/tecnico/modelo-de-dados.md).

## Instalação local

Pré-requisitos: Python 3.12 e um banco PostgreSQL acessível (pode ser um projeto Supabase próprio).

1. **Clone o repositório e crie o ambiente virtual.**

   ```powershell
   git clone https://github.com/eduroqu3/Trilha.git
   cd Trilha
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Crie o arquivo de variáveis.**

   ```powershell
   Copy-Item .env.local.example .env
   ```

   Preencha `DJANGO_SECRET_KEY` e `DATABASE_URL`. Para não enviar emails reais durante o desenvolvimento, use `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`.

3. **Prepare o banco.**

   ```powershell
   python manage.py migrate
   ```

4. **Crie um acesso administrativo.**

   ```powershell
   python manage.py createsuperuser
   ```

5. **Rode o servidor.**

   ```powershell
   python manage.py runserver
   ```

   A landing page fica em http://127.0.0.1:8000 e a área interna em http://127.0.0.1:8000/conta/entrar/.

6. **Confira a instalação.**

   ```powershell
   python manage.py check
   python manage.py test
   ```

Os testes criam um banco temporário a partir da `DATABASE_URL`; para não interferir em um banco de demonstração, aponte a variável para um PostgreSQL de desenvolvimento. As rotinas de teste, as convenções e o caminho para acrescentar funcionalidades estão em [Desenvolvimento](docs/tecnico/desenvolvimento.md).

## Estrutura do repositório

```text
accounts/     domínio, views, formulários, métricas, resultados, emails, comandos e testes
config/       configurações por ambiente, URLs, WSGI e páginas de erro
templates/    landing, autenticação, área interna e emails
static/       CSS, JavaScript e imagens
docs/         documentação de produto, de uso e técnica
build.sh      instalação das dependências, checagem e coleta de estáticos
render.yaml   declaração do Web Service publicado
```

## Documentação

O índice completo está em [docs/README.md](docs/README.md).

| Documento | Para quem | Conteúdo |
| --- | --- | --- |
| [Visão do produto](docs/produto/visao-do-produto.md) | Todos | Problema, proposta, princípios e limites |
| [Privacidade e anonimato](docs/produto/privacidade-e-anonimato.md) | Todos | O que é protegido e como |
| [Guia do aluno](docs/uso/guia-do-aluno.md) | Estudantes | Como responder e acompanhar avisos |
| [Guia do professor](docs/uso/guia-do-professor.md) | Professores | Resultados, devolutivas e turmas |
| [Guia da coordenação](docs/uso/guia-da-coordenacao.md) | Coordenação | Ciclos, pessoas, moderação e relatórios |
| [Guia do administrador](docs/uso/guia-do-administrador.md) | Administração | Cadastros, escolas e modo demonstrativo |
| [Perguntas frequentes](docs/uso/perguntas-frequentes.md) | Todos | Dúvidas comuns em linguagem simples |
| [Arquitetura](docs/tecnico/arquitetura.md) | Equipe técnica | Stack, camadas, módulos e segurança |
| [Modelo de dados](docs/tecnico/modelo-de-dados.md) | Equipe técnica | Tabelas, relacionamentos, migrações e RLS |
| [Emails](docs/tecnico/emails.md) | Equipe técnica | Cada aviso, quando sai e para quem |
| [Operação](docs/tecnico/operacao.md) | Equipe técnica | Variáveis, deploy, banco, seed e monitoramento |
| [Desenvolvimento](docs/tecnico/desenvolvimento.md) | Equipe técnica | Testes, convenções e novas funcionalidades |

## Deploy

O serviço publicado é declarado em `render.yaml` e atualiza a cada push na branch `ProjetoFinal`. O build instala as dependências, roda `check --deploy` e coleta os estáticos; as migrações são aplicadas ao banco antes ou logo depois da publicação. Os passos, as variáveis e a verificação de saúde estão em [Operação](docs/tecnico/operacao.md).

## Dados de demonstração

O comando `seed_synthetic_data` recria um cenário escolar fictício com escolas, pessoas, ciclos, respostas, comentários e avisos. O TRILHA não deve receber dados pessoais reais em ambientes de demonstração; o uso com dados de escolas reais segue a política de privacidade da instituição que opera a plataforma.

## Créditos

Projeto acadêmico do curso de Desenvolvimento de Sistemas do SENAI Morvan Figueiredo (SESI DEV4), orientado pelo professor Johnny Braga, com os integrantes Eduardo Vieira Roque, Gustavo Costa Trindade, Guilherme Vilares, Aron Maesta e Diogo Ferrata.

A imagem de abertura da landing page é de Vitaly Gariev (`@silverkblack`) na Unsplash, imagem `TB5HpfJf7mA`, salva em `static/img/proposta-estudantes-vitaly-gariev.jpg`, com atribuição visível na própria página.
