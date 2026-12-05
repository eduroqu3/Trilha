# TRILHA — escuta que vira caminho

<p align="center">
  <img src="static/img/logo-completo.png" alt="Marca TRILHA" width="320">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Em%20desenvolvimento-E6A447?style=flat-square" alt="Status: em desenvolvimento">
  <img src="https://img.shields.io/badge/Django-5.2-1F6B56?style=flat-square" alt="Django 5.2">
  <img src="https://img.shields.io/badge/Deploy-Render-1E3A30?style=flat-square" alt="Deploy no Render">
</p>

<p align="center">
  <img src="static/img/escuta-coletiva.jpg" alt="Professor e estudantes em uma sala de aula" width="900">
</p>

<p align="center"><sub>Imagem ilustrativa — foto de <a href="https://unsplash.com/@heyquilia">Quilia</a>, via <a href="https://unsplash.com/photos/zFSo6bnZJTw">Unsplash</a>. Não é uma captura da plataforma.</sub></p>

> Sua experiência pode melhorar a próxima aula.

O TRILHA é uma plataforma web de escuta pedagógica: estudantes avaliam professores e a coordenação; professores e coordenação consultam informações agregadas adequadas ao seu papel, para apoiar conversas sobre aprendizagem sem ranking ou veredito.

## Acesso online

- Aplicação: https://trilhaatual.onrender.com
- Área interna: https://trilhaatual.onrender.com/conta/painel/
- Deploy automático no Render a partir da branch `master`.

O plano free pode hibernar a instância; a primeira visita após inatividade pode levar alguns segundos.

## Estado atual (05/12/2026)

- Fluxos de cadastro/aprovação de escola, gestão escolar, ciclos e questionários, avaliação docente e da coordenação, moderação, devolutivas, avisos, lembretes, resultados e exportações.
- Área interna reformulada em creme, branco, verde profundo e dourado; listas com busca, ordenação e paginação; badges padronizadas; foco visível e navegação por teclado.
- Banco PostgreSQL no Supabase Trilha de testes, com RLS habilitado e seed sintético.
- Envio transacional pela API do Brevo, com registro de entregas.
- `manage.py check` sem apontamentos e **78 testes** aprovados.
- Auditorias de layout em 360 px e de acessibilidade sem ocorrências críticas.

## Perfis

| Perfil | Papel |
| --- | --- |
| Aluno | Responde avaliações das próprias matrículas e acompanha avisos e indicadores liberados |
| Professor | Consulta resultados agregados próprios, devolutivas e inclui alunos nas suas turmas |
| Coordenação | Administra escola, usuários, estrutura, ciclos, questionários, lembretes, moderação, avisos e resultados |
| Administrador | Modera cadastros, gerencia escolas e usa o modo demonstrativo |

Regras centrais: mínimo de cinco respostas para divulgar qualquer indicador; respostas anônimas sem vínculo com participações; comparações apenas entre ciclos equivalentes e encerrados; nenhuma lista de quem respondeu.

## Stack

- Python 3.12 + Django 5.2
- PostgreSQL (Supabase)
- Templates Django, HTML, CSS (Tailwind 4) e JavaScript
- Gunicorn + WhiteNoise no Render
- Brevo para email transacional

## Estrutura

```text
accounts/     domínio, views, formulários, métricas, email, testes e comandos
config/       settings, URLs, WSGI e páginas de erro
templates/    landing, autenticação, área interna e emails
static/       CSS, JS, imagens e fonte Tailwind
scripts/      captura e auditoria visual com Playwright
capturas/     histórico visual (não é fonte de código)
docs/         guia de produto e guia técnico
```

## Execução local

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.local.example .env   # preencha DATABASE_URL, chave e email
.\.venv\Scripts\python manage.py migrate --settings=config.settings.local
.\.venv\Scripts\python manage.py runserver --settings=config.settings.local
```

Acesse `http://127.0.0.1:8000`.

## Seed e credenciais de teste

O seed só roda no Supabase Trilha de testes e exige confirmação explícita:

```powershell
.\.venv\Scripts\python manage.py seed_synthetic_data --reset-all `
  --confirm-project-ref jgslsdtuzocjldwxnztw --settings=config.settings.local
```

Senha de todas as contas: `Trilha`.

- Coordenação: `seed-coordenacao@example.test`
- Professores: `seed-docente-1@example.test` a `seed-docente-6@example.test`
- Alunos: `seed-aluno-1@example.test` a `seed-aluno-7@example.test`

Contas administrativas são criadas por `seed_auth`. Use apenas dados sintéticos.

## Testes

```powershell
.\.venv\Scripts\python manage.py check --settings=config.settings.local
.\.venv\Scripts\python manage.py test --noinput --settings=config.settings.local
```

## Documentação

- [Guia de produto](docs/GUIA_PRODUTO.md) — fluxos, regras, perfis e limitações.
- [Guia técnico](docs/GUIA_TECNICO.md) — setup, banco, email, deploy, testes e performance.
- [Índice histórico de capturas](capturas/INDICE.md).

## Próximos passos

- Padronizar estados vazios de cards e painéis.
- Criar o cron `trilha-lembretes` no Render.
- Validar entrega real de email pelo Brevo em produção.
- Manter comparações institucionais fora do escopo até validação com escolas reais e revisão de privacidade.
