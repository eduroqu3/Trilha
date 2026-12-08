# Desenvolvimento

Este documento complementa o guia de instalação do [README](../../README.md#instalação-local) com as rotinas de teste, as convenções de código e o caminho para acrescentar funcionalidades.

## 1. Ambiente

| Requisito | Versão |
| --- | --- |
| Python | 3.12 |
| PostgreSQL | 15 ou superior (o projeto usa o Supabase) |
| Dependências | `requirements.txt` |

O ambiente virtual fica em `.venv` e não é versionado. O arquivo `.env` guarda as variáveis locais e também não é versionado; use `.env.local.example` como modelo.

Comandos úteis no Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py runserver
python manage.py check
python manage.py makemigrations accounts
python manage.py migrate
```

## 2. Testes

A suíte usa o `TestCase` do Django e cria um banco temporário a partir da `DATABASE_URL` configurada. Para não tocar no banco de demonstração, aponte a `DATABASE_URL` para um PostgreSQL de desenvolvimento.

```powershell
$env:DJANGO_SETTINGS_MODULE="config.settings.local"
python manage.py test
```

Arquivos de teste:

| Arquivo | Cobertura |
| --- | --- |
| `accounts/tests.py` | Autenticação, escola, estrutura, ciclos, respostas, resultados, moderação, avisos, devolutivas, emails, configurações e apresentação |
| `accounts/test_presentation.py` | Atividade de apresentação por QR Code |
| `accounts/test_seed_synthetic_data.py` | Estrutura do cenário sintético |

Para rodar um grupo específico:

```powershell
python manage.py test accounts.tests.CommunicationFlowTests
```

Antes de publicar, rode também a checagem de produção, que valida a configuração de segurança:

```powershell
python manage.py check --deploy --settings=config.settings.production
```

## 3. Convenções de código

- **Idioma:** nomes de tabelas, textos de interface, mensagens de erro e comentários são escritos em português; identificadores Python seguem o padrão do Django em inglês quando representam o framework.
- **Tabelas:** cada modelo declara `Meta.db_table` com o prefixo de domínio (`escola_`, `avaliacao_`, `comunicacao_`).
- **Views:** cada view valida sessão, papel e escola antes de consultar dados; acesso indevido retorna 404 em vez de 403, para não revelar a existência do registro.
- **Templates:** `internal_base.html` é a casca da área interna; parciais começam com `_` e recebem apenas o contexto necessário.
- **Estáticos:** todo arquivo referenciado por `{% static %}` precisa existir em `static/`; não há compilação no build.
- **Emails:** use `send_once` com `kind`, `target_type` e `target_id` únicos por evento.
- **Migrações:** nunca edite uma migração já aplicada; crie uma nova e mantenha os nomes das tabelas estáveis.

## 4. Como acrescentar uma funcionalidade

1. **Modelo** — crie ou altere a entidade em `accounts/models.py`, com `db_table`, restrições e índices.
2. **Migração** — gere com `makemigrations accounts`, revise o SQL esperado e aplique com `migrate`.
3. **Formulário** — coloque validações em `accounts/forms.py`.
4. **View** — implemente em `accounts/views.py` ou no módulo de domínio correspondente e registre a rota em `accounts/urls.py`.
5. **Template** — crie a página a partir de `internal_base.html` e inclua os parciais necessários.
6. **Email** — se a ação precisa avisar alguém, chame `send_once` com um novo `kind` e registre-o em [Emails](emails.md).
7. **Teste** — cubra o fluxo feliz e as negações de acesso.
8. **Documentação** — atualize o guia de uso e, se houver mudança de schema, o [Modelo de dados](modelo-de-dados.md).

## 5. Padrões de qualidade

- Textos de interface curtos, com linguagem de escola e sem jargão técnico.
- Mensagens de erro que explicam o próximo passo, sem expor detalhes internos.
- Formulários acessíveis: rótulos associados, foco visível, `aria-*` nos componentes interativos.
- Consultas de listas e resultados com `select_related`/`prefetch_related` e paginação.
- Nenhum dado pessoal real em testes, seeds, capturas ou exemplos.

## 6. Desempenho e ações assíncronas

Cada tela autenticada parte de duas consultas fixas: a sessão e o usuário com a escola. O backend `accounts.backends.TrilhaModelBackend` carrega a escola junto do usuário para que o nome da instituição não custe outra ida ao banco.

As telas carregam os dados uma única vez e repassam as mesmas listas para as views, os formulários e os templates. `PlainChoiceField` e `PlainMultipleChoiceField` aceitam `PlainOptionList`, uma lista já carregada que se comporta como queryset, o que evita repetir a consulta de turmas, disciplinas e pessoas ao montar um `select`. Funções de apoio como `participants_summary`, `period_selections` e `questions_for_period` também recebem ou guardam o que já foi consultado no mesmo pedido.

Emails de aviso saem por `send_once_async`, que abre uma thread quando `EMAIL_SEND_IN_BACKGROUND` está ligado (produção) e envia de forma síncrona nos testes. Use `send_once` apenas quando a resposta depender do resultado do envio.

As ações rápidas — alternar turma, disciplina ou acesso, cancelar convite, excluir vínculo, marcar aviso como lido, moderar comentário — respondem em JSON quando a requisição traz `X-Requested-With: XMLHttpRequest`. O helper `accounts.utils.is_ajax` centraliza essa checagem e as views devolvem `{"ok": true, "message": ...}` com os dados que a página precisa atualizar. No navegador, `static/js/actions.js` intercepta qualquer formulário marcado com `data-ajax-action`, mostra o aviso por `window.trilhaToast` e atualiza a linha afetada sem recarregar a tela. Formulários sem essa marcação seguem o fluxo tradicional, com `messages` e redirecionamento.

Filtros e abas de resultados, moderação e painéis usam o parâmetro `parcial=1` ou o mesmo cabeçalho para renderizar apenas o trecho alterado. Ao criar uma nova tela, prefira devolver o parcial em vez da página inteira e reutilize os scripts existentes antes de criar outro.
