# Banco de dados

## Tecnologia e escopo autorizado

Todos os ambientes, checks e testes usam PostgreSQL por `DATABASE_URL`; SQLite é proibido. A configuração base falha se a variável estiver ausente. O único projeto autorizado é o Supabase **Trilha**, ref `jgslsdtuzocjldwxnztw`; não use outros projetos nem PostgreSQL do Render.

Models e migrations Django versionadas são a fonte de verdade do schema. DDL feita externamente precisa ser refletida em migration.

## MER inicial do sistema de avaliação

Este MER é um **norte conceitual inicial**, não uma especificação final nem um schema já criado. Ele resume as entidades necessárias ao planejamento em [`PRODUTO.md`](PRODUTO.md). A implementação deverá adaptar os nomes e detalhes aos models Django existentes, preservar as regras de autorização e privacidade e criar o schema somente por migrations revisadas.

```mermaid
erDiagram
    ESCOLA ||--o{ USUARIO : possui
    ESCOLA ||--o{ TURMA : organiza
    ESCOLA ||--o{ DISCIPLINA : oferece
    USUARIO ||--o{ MATRICULA : aluno
    TURMA ||--o{ MATRICULA : recebe
    USUARIO ||--o{ VINCULO_ENSINO : professor
    TURMA ||--o{ VINCULO_ENSINO : turma
    DISCIPLINA ||--o{ VINCULO_ENSINO : disciplina
    VINCULO_ENSINO ||--o{ AVALIACAO_PROFESSOR : avaliado_em
    PERIODO_AVALIACAO ||--o{ AVALIACAO_PROFESSOR : agrupa
    AVALIACAO_PROFESSOR ||--o{ PARTICIPACAO : controla
    USUARIO ||--o{ PARTICIPACAO : participa
    AVALIACAO_PROFESSOR ||--o{ RESPOSTA_ANONIMA : agrega
    PERGUNTA ||--o{ RESPOSTA_ANONIMA : responde
    AVALIACAO_PROFESSOR ||--o{ COMENTARIO : recebe
    ESCOLA ||--o{ NOTA_COORDENACAO : agrega
    USUARIO ||--o{ CONTROLE_INTERVALO_COORDENACAO : limita
    ESCOLA ||--o{ CONTROLE_INTERVALO_COORDENACAO : aplica
    USUARIO ||--o{ DEVOLUTIVA : coordena
    USUARIO ||--o{ DEVOLUTIVA : recebe
    DEVOLUTIVA ||--o{ MENSAGEM_DEVOLUTIVA : contem
    USUARIO ||--o{ MENSAGEM_DEVOLUTIVA : envia
    ESCOLA ||--o{ AVISO : publica
    USUARIO ||--o{ AVISO : autor
    AVISO ||--o{ DESTINO_TURMA_AVISO : direciona
    TURMA ||--o{ DESTINO_TURMA_AVISO : recebe
    AVISO ||--o{ DESTINO_USUARIO_AVISO : direciona
    USUARIO ||--o{ DESTINO_USUARIO_AVISO : recebe

    ESCOLA {
        id identificador
    }
    USUARIO {
        id identificador
        escola_id referencia
        papel aluno_professor_coordenacao
    }
    TURMA {
        id identificador
        escola_id referencia
        nome texto
    }
    DISCIPLINA {
        id identificador
        escola_id referencia
        nome texto
    }
    MATRICULA {
        id identificador
        usuario_aluno_id referencia
        turma_id referencia
    }
    VINCULO_ENSINO {
        id identificador
        professor_id referencia
        turma_id referencia
        disciplina_id referencia
    }
    PERIODO_AVALIACAO {
        id identificador
        escola_id referencia
        inicio data
        fim data
    }
    AVALIACAO_PROFESSOR {
        id identificador
        vinculo_ensino_id referencia
        periodo_id referencia
    }
    PARTICIPACAO {
        id identificador
        aluno_id referencia
        avaliacao_id referencia
        registrada_em data_hora
    }
    PERGUNTA {
        id identificador
        texto texto
        tipo escala_ou_geral
    }
    RESPOSTA_ANONIMA {
        id identificador
        avaliacao_id referencia
        pergunta_id referencia
        nota inteiro_1_a_5
    }
    COMENTARIO {
        id identificador
        avaliacao_id referencia
        texto texto
        estado pendente_aprovado_oculto
    }
    NOTA_COORDENACAO {
        id identificador
        escola_id referencia
        nota inteiro_1_a_5
        mes_referencia data
    }
    CONTROLE_INTERVALO_COORDENACAO {
        id identificador
        aluno_id referencia
        escola_id referencia
        avaliavel_novamente_em data
    }
    DEVOLUTIVA {
        id identificador
        coordenador_id referencia
        professor_id referencia
        criada_em data_hora
        estado estado
    }
    MENSAGEM_DEVOLUTIVA {
        id identificador
        devolutiva_id referencia
        autor_id referencia
        texto texto
        enviada_em data_hora
    }
    AVISO {
        id identificador
        escola_id referencia
        autor_id referencia
        escopo todos_turmas_usuarios
        publicado_em data_hora
    }
    DESTINO_TURMA_AVISO {
        aviso_id referencia
        turma_id referencia
    }
    DESTINO_USUARIO_AVISO {
        aviso_id referencia
        usuario_id referencia
    }
```

### Regras conceituais do modelo

- Usuários pertencem a uma escola e têm um papel. Matrículas ligam alunos a turmas; vínculos de ensino identificam professor, turma e disciplina. A avaliação de professor liga esse vínculo a um período.
- `PARTICIPACAO` controla a resposta única por aluno e avaliação. `RESPOSTA_ANONIMA` **não** possui referência ao aluno ou à participação e não deve compartilhar com ela um identificador individual. Essa separação é intencional: a contagem de participação não pode ser usada para reconstruir quem deu cada nota.
- A avaliação contínua da coordenação usa `CONTROLE_INTERVALO_COORDENACAO` para limitar cada aluno a uma nova participação após 90 dias. Esse controle não se relaciona com `NOTA_COORDENACAO`; as notas guardam somente a escola, o valor e uma referência mensal para permitir agregação dos últimos 12 meses.
- O limiar de cinco respostas deve ser aplicado nos resultados derivados, incluindo filtros, comparações e exportações. Comentários não carregam referência ao autor e só podem ser exibidos após moderação.
- Dashboards e relatórios devem derivar dos registros válidos, sem duplicar métricas como fonte independente da verdade. Avisos para a escola toda podem usar o escopo do próprio aviso; os destinos por turma ou usuário representam os demais casos.
- A ausência de vínculo direto reduz a possibilidade de associação, mas não elimina inferências por horário, grupo pequeno ou conteúdo de comentário. Evitar metadados desnecessários e não prometer anonimato absoluto.
- Lembretes de email podem ser gerados a partir de avaliações, avisos e devolutivas pendentes; não é necessário introduzir uma entidade de negócio para email neste MER inicial.

## Operações e dados de teste

Não execute `migrate`, DDL, DML ou alteração de produção sem autorização explícita e revisão de impacto. Testes autorizados em banco real devem usar apenas o Supabase Trilha e dados sintéticos; backup e plano de reversão não são requisitos para esses testes. Nunca copie dados reais.

A suíte Django pode criar um banco/schema de teste. Antes de executá-la, confirme que `DATABASE_URL` aponta para o alvo autorizado e seguro; não rode testes que possam escrever em produção sem autorização explícita.

## RLS

A última situação documentada para as tabelas públicas Django é RLS desabilitado. Isso é um risco se uma chave pública do Supabase for exposta; a aplicação atual acessa o PostgreSQL pelo backend Django e não expõe uma chave Supabase no frontend. Não habilite RLS sem políticas compatíveis com o acesso Django e autorização explícita: habilitar sem políticas pode bloquear a aplicação. Confirme o estado atual por leitura autorizada antes de qualquer ação.

## Diagnóstico e comandos

Consultas diagnósticas devem ser somente leitura, selecionar apenas as colunas necessárias, incluir `LIMIT` explícito e paginar leituras extensas.

Checks de configuração e conexão:

```powershell
python manage.py check --settings=config.settings.local
python manage.py shell --settings=config.settings.local -c "from django.db import connection; connection.ensure_connection(); print(connection.vendor)"
```

A conexão é confirmada por `ensure_connection()`. A suíte usa apenas dados sintéticos e pode criar banco/schema de teste, conforme a seção anterior:

```powershell
python manage.py test accounts --noinput --settings=config.settings.local
```

O build executa `python manage.py check --deploy`; migrations permanecem fora do build.
