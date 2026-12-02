# TRILHA — landing page

Landing page em português brasileiro, servida por Django 5.2. Atualmente, este repositório não implementa sistema interno, autenticação ou API; os requisitos do produto estão em `docs/SISTEMA_INTERNO.md`. A landing não usa banco de dados de aplicação; imagens ficam em `static/img/`.

## Requisitos

- Python 3.12
- Dependências fixadas em `requirements.txt`

## Executar localmente

No Windows, usando PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py runserver
```

Em Linux ou macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py runserver
```

Se o ambiente virtual estiver quebrado ou apontar para um Python removido, recrie `.venv` e reinstale `requirements.txt`. Abra `http://127.0.0.1:8000/`; a página inicial é servida por `config.views.landing_page`.

## CSS

`static/css/app.css` é o arquivo compilado, versionado e servido pelo Django; a fonte é `static/src/input.css`. Para regenerar o CSS, baixe o executável standalone Tailwind CSS v4.3.5 apropriado ao sistema na [página oficial de releases](https://github.com/tailwindlabs/tailwindcss/releases/tag/v4.3.5). Exemplo para Linux x86_64, sem Node.js:

```bash
curl -fL https://github.com/tailwindlabs/tailwindcss/releases/download/v4.3.5/tailwindcss-linux-x64 -o /tmp/tailwindcss
chmod +x /tmp/tailwindcss
/tmp/tailwindcss -i static/src/input.css -o static/css/app.css --minify
```

## Documentação

Consulte apenas o guia pertinente à tarefa:

- [`docs/SISTEMA_INTERNO.md`](docs/SISTEMA_INTERNO.md): requisitos do produto e estado de implementação.
- [`docs/IDENTIDADE_VISUAL.md`](docs/IDENTIDADE_VISUAL.md): marca, design, acessibilidade e tom de voz.
- [`docs/CONEXAO_SUPABASE.md`](docs/CONEXAO_SUPABASE.md): conexão PostgreSQL/Django, migrations e limites de operação.
- [`docs/GUIA_CONFIGURACAO_AMBIENTE.md`](docs/GUIA_CONFIGURACAO_AMBIENTE.md): escopo, configuração e instruções do agente.
