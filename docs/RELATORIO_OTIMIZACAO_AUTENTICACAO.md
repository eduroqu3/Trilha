# Relatório — otimização da autenticação hospedada

## Escopo

A otimização seguiu somente a sequência aprovada:

1. medição antes das alterações;
2. instrumentação do login sem registrar dados sensíveis;
3. eliminação da consulta adicional da escola com `select_related`;
4. aumento de `DATABASE_CONN_MAX_AGE` de 60 para 300 segundos;
5. avaliação do `--preload` do Gunicorn;
6. comparação antes/depois.

A auditoria de login permaneceu síncrona. Não foram executadas migrations nem alterados dados do Supabase.

## Diagnóstico inicial

O dashboard do serviço Render `TrilhaAtual` informa que a instância gratuita pode suspender após inatividade e que o primeiro acesso pode demorar 50 segundos ou mais. Fonte consultada: [dashboard do serviço](https://dashboard.render.com/web/srv-dc81hol9el5s739hrv00).

A medição abaixo ocorreu com o serviço disponível, portanto não representa necessariamente o pior caso de cold start após suspensão completa.

## Medição antes das alterações

Conta usada: conta sintética de coordenação. Foram registrados somente caminho, status HTTP e duração; nenhuma senha, sessão ou dado de usuário foi registrado.

| Operação | Resultado | Tempo aproximado |
|---|---:|---:|
| Primeiro `GET /` | HTTP 200 | 425,9 ms |
| `GET /` seguinte 1 | HTTP 200 | 352,6 ms |
| `GET /` seguinte 2 | HTTP 200 | 194,0 ms |
| `GET /` seguinte 3 | HTTP 200 | 194,6 ms |
| Primeiro `POST /conta/entrar/` válido | HTTP 302 | 4.958,7 ms |
| Painel após primeiro login | HTTP 200 | 1.403,5 ms |
| Segundo `POST /conta/entrar/` válido, serviço aquecido | HTTP 302 | 4.058,9 ms |
| Painel após segundo login | HTTP 200 | 585,2 ms |

O primeiro script de medição teve uma tentativa com HTTP 403 por não enviar o cabeçalho `Referer` exigido pelo CSRF. Essa tentativa foi descartada; a medição acima foi repetida corretamente com CSRF e `Referer`.

## Alterações realizadas

### Busca do usuário e escola

Foi adicionado `get_by_natural_key()` ao `UserManager`, usando:

```python
self.select_related("school").get(email__iexact=username)
```

O backend padrão do Django continua sendo utilizado, mas a escola é carregada junto com o usuário durante a autenticação. Assim, `user.school.is_active` não precisa provocar uma consulta adicional.

### Instrumentação do login

O fluxo passou a registrar no console do Render somente:

- resultado (`success`, `blocked` ou `invalid`);
- tempo de validação do formulário e senha;
- tempo da criação da sessão;
- tempo da auditoria;
- tempo total.

Não são registrados email, ID de usuário, senha, token ou cookie.

### Conexões PostgreSQL

O valor foi alterado para:

```text
DATABASE_CONN_MAX_AGE=300
```

A alteração foi feita no `render.yaml` e também na variável efetiva do serviço Render, usando a interface do serviço sem substituir as demais variáveis.

### Gunicorn

O start command foi alterado de:

```text
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120
```

para:

```text
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --preload
```

Workers e timeout não foram alterados.

## Medição depois das alterações

| Operação | Resultado | Tempo aproximado |
|---|---:|---:|
| Primeiro `GET /` após deploy | HTTP 200 | 232,2 ms |
| `GET /` seguinte 1 | HTTP 200 | 220,2 ms |
| `GET /` seguinte 2 | HTTP 200 | 220,1 ms |
| `GET /` seguinte 3 | HTTP 200 | 179,3 ms |
| Primeiro `POST /conta/entrar/` válido | HTTP 302 | 4.486,4 ms |
| Painel após primeiro login | HTTP 200 | 1.356,5 ms |
| Segundo `POST /conta/entrar/` válido, serviço aquecido | HTTP 302 | 3.571,0 ms |
| Painel após segundo login | HTTP 200 | 584,7 ms |

### Tempos internos observados no Render

Os logs instrumentados registraram dois logins válidos:

```text
validation_ms=3097.5 login_ms=663.0 audit_ms=135.5 total_ms=3896.4
validation_ms=2243.5 login_ms=631.9 audit_ms=127.4 total_ms=3003.0
```

A interpretação é:

- a validação do formulário e do hash da senha é o maior componente do login;
- a criação da sessão ficou em torno de 0,63 segundo;
- a auditoria síncrona ficou em torno de 0,13 segundo;
- a auditoria não foi alterada e não é a principal causa da demora observada;
- o `select_related` remove a consulta adicional da escola, mas não elimina o custo do hash de senha nem a latência de rede do Render/Supabase.

## Validações

- `python manage.py test accounts --noinput --settings=config.settings.local`: 7 testes passaram usando PostgreSQL Supabase.
- `python manage.py check --settings=config.settings.local`: passou.
- `check --deploy` com configuração de produção: passou com os avisos de segurança esperados ao executar localmente sem o ambiente HTTPS completo.
- A configuração do Gunicorn com `--preload` foi aplicada no Render e o deploy terminou com status `live`.
- O teste direto do Gunicorn no Windows não é possível porque o Gunicorn depende do módulo Unix `fcntl`. Isso não invalida a configuração de produção, que roda em Linux no Render.
- O serviço Render confirmou o start command efetivo com `--preload`.
- Nenhuma migration foi executada.
- Nenhum dado foi alterado no Supabase.

## Resultado e próximos limites

As alterações foram aplicadas sem mudar o plano do Render e sem alterar a auditoria síncrona. Houve melhora nos acessos públicos, mas o tempo do POST de autenticação permaneceu na faixa de 3,6–4,5 segundos nos testes realizados. O principal componente observado é a validação do hash da senha no ambiente hospedado.

O cold start completo do plano gratuito continua sendo uma limitação do serviço: o próprio Render informa que uma instância suspensa pode acrescentar 50 segundos ou mais ao primeiro acesso. As alterações de código e configuração reduzem trabalho evitável e melhoram conexões e inicialização, mas não conseguem remover essa suspensão do plano gratuito.

Não foram feitas alterações fora da sequência autorizada, como trocar o algoritmo de hash, remover a auditoria, adicionar Redis/Celery ou alterar o plano do Render.

## Publicação

Commit publicado em `origin/master`:

```text
f2dca08 Otimiza autenticação e inicialização do Render
```

Deploy Render correspondente: status `live`.
