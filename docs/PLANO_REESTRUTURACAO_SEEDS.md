# Plano para reestruturação dos seeds de apresentação

## Objetivo

Reorganizar os dados de demonstração do TRILHA para que uma única execução prepare um ambiente coerente e navegável para apresentação do TCC. O cenário deverá permitir visualizar os recursos dos quatro perfis, apresentar resultados divulgáveis e manter dados fictícios, consistentes e fáceis de reconhecer.

Este arquivo é um plano. Ele não altera os comandos de seed, o banco de dados nem as credenciais existentes.

## Direção proposta

Consolidar `seed_auth` e `seed_synthetic_data` em um único comando público de apresentação, por exemplo:

```powershell
python manage.py seed_demo
```

O novo comando será o ponto de entrada para criar ou reconstruir o conjunto de dados de demonstração, incluindo as contas de acesso. A implementação pode manter funções auxiliares internas para separar responsabilidades, mas usuários não precisarão executar dois seeds diferentes nem conciliar conjuntos incompatíveis de contas.

O fluxo deverá ser idempotente: executar novamente deve produzir o mesmo cenário lógico sem duplicar escolas, contas, ciclos, avaliações, respostas ou registros relacionados. Quando for necessário limpar e reconstruir os dados, o modo de reset deverá ser explícito e limitado ao banco destinado à apresentação, preservando schema e migrations. A confirmação e a identificação do banco-alvo devem seguir um mecanismo compatível com a configuração adotada pelo projeto.

## Cenário escolar fictício

Usar nomes legíveis e plausíveis em português, com relações coerentes entre as entidades. A proposta inicial é:

- **Escola:** SESI — unidade fictícia de demonstração, identificada claramente como cenário sintético quando necessário.
- **Coordenação:** Ana Coordenadora.
- **Professores:** Carlos Professor, Mariana Professora e outros nomes fictícios suficientes para demonstrar listas, filtros e comparações.
- **Turmas:** `1º Ano A EM`, `1º Ano B EM`, `2º Ano A EM` e demais turmas necessárias às telas.
- **Disciplinas:** Matemática, Língua Portuguesa, Ciências, História e outras disciplinas relacionadas às avaliações demonstradas.
- **Alunos:** nomes fictícios associados às turmas e avaliações correspondentes.
- **Ciclo:** ciclo de avaliação com datas que o deixem aberto para os fluxos de participação a demonstrar; incluir também registros de outros ciclos quando forem necessários para exibir histórico e comparação.
- **Conteúdo:** títulos, avisos, devolutivas e comentários de exemplo em linguagem escolar, variados e adequados a uma apresentação acadêmica.

O nome da escola e das pessoas são rótulos demonstrativos, não afirmações sobre uma instituição ou pessoas reais. Se a apresentação usar um nome institucional real, confirmar a autorização antes de incluí-lo no conjunto distribuído.

## Emails e credenciais dos perfis

Todas as contas comuns do seed usarão a senha compartilhada **`Trilha`**, conforme solicitado para facilitar a apresentação. O valor deverá ser centralizado em um único local, nunca repetido em várias rotinas de criação de usuários.

Os endereços devem ser simples, previsíveis e claramente fictícios. Para assegurar que não sejam endereços operacionais, utilizar um domínio reservado para testes, como `.test`, em vez de um domínio público como `seed.com`. Exemplos:

- `ana.coordenadora@trilha.test`
- `carlos.professor@trilha.test`
- `mariana.professora@trilha.test`
- `aluno.01@trilha.test`
- `administrador@trilha.test` (superuser de apresentação, quando esse for o email configurado)

O guia de apresentação futuro deverá listar emails de demonstração e a senha comum. A senha é uma conveniência do cenário de TCC e não deve ser tratada como uma credencial de usuário real.

## Cobertura funcional e de dados

Antes da implementação, cruzar os modelos, métricas, rotas, templates e permissões para montar uma matriz de cobertura. O cenário deve preencher todas as tabelas de negócio que sustentam telas e relações exibidas e conter registros suficientes para que todas as dimensões de resultado que dependem do limiar possam ser mostradas.

### Avaliações e resultados

- Criar pelo menos seis participações/conjuntos de respostas válidos para cada avaliação docente que deva exibir resultados, superando o limiar atual de cinco respostas.
- Preencher todas as perguntas ativas aplicáveis; incluir distribuição variada de notas entre 1 e 5 e a opção “Não se aplica” onde suportada, para que gráficos, médias e detalhamentos tenham variação visível.
- Criar comentários em estados distintos usados pelo sistema — pendente, aprovado e oculto — com texto fictício apropriado para demonstrar moderação e exibição.
- Popular avaliação da coordenação com ao menos seis notas agregáveis e controles de elegibilidade coerentes, permitindo consultar o resultado e apresentar o fluxo de participação quando aplicável.
- Incluir dados em ciclos diferentes se necessários para que histórico, filtros e comparação disponíveis na interface tenham conteúdo.
- Conferir que nenhuma dimensão exibida como resultado fique abaixo do limiar de divulgação.

### Gestão e administração

- Incluir registros coerentes de escola, usuários, turmas, disciplinas, matrículas, vínculos de docência, convites e auditoria, conforme as tabelas e telas existentes.
- Incluir estados de cadastro escolar necessários para apresentar os fluxos administrativos disponíveis, como escolas pendentes, aprovadas e recusadas, quando o painel os apresentar.
- Preparar usuários e convites com estados compatíveis com os fluxos de ativação demonstráveis, sem criar endereços de email reais.
- Garantir que a coordenação, professores e alunos tenham associações escolares consistentes para que seus painéis e filtros exibam conteúdo.

### Comunicação e lembretes

- Criar devolutivas com conversas completas entre coordenação e professores.
- Criar avisos nos escopos disponíveis — todos os alunos, turmas selecionadas e alunos selecionados — e registros de leitura variados.
- Preencher registros de entrega de email de forma sintética, sem enviar mensagens reais durante a geração do cenário.
- Configurar lembretes e registros de execução de modo a demonstrar as telas e estados correspondentes sem disparar notificações externas como efeito colateral do seed.

### Tabelas auxiliares e consistência

Tabelas próprias do Django para migrations, tipos de conteúdo, permissões, sessões e registros administrativos devem ser tratadas conforme o papel de cada uma. O seed deve criar dados de suporte apenas quando necessários à apresentação, sem substituir metadados que o Django gera por migrations ou sinais do framework. Validar também as tabelas de relacionamento Many-to-Many e restrições únicas para evitar associações incompletas ou duplicadas.

## Superuser único e credenciais configuráveis

A aplicação de apresentação deve manter **exatamente um usuário com `is_superuser=True`** após a execução do seed. O comando deverá verificar essa condição ao final e falhar de forma clara se não puder garanti-la.

### Forma de configuração proposta

Permitir escolher email e senha do superuser sem editar o código, preferencialmente por argumentos do comando com valores padrão fornecidos por variáveis de ambiente. Por exemplo:

```powershell
python manage.py seed_demo `
  --admin-email administrador@trilha.test `
  --admin-password "Trilha"
```

Os nomes finais dos argumentos e variáveis serão definidos na implementação. O comando não deve imprimir a senha em logs ou na saída normal. A configuração deve validar email não vazio e senha não vazia, definir a conta selecionada como ativa, staff e superuser, e permitir atualizar tanto email quanto senha em uma nova execução.

### Reconciliação da conta

- Localizar ou criar a conta canônica usando o email configurado.
- Atualizar as credenciais e atributos necessários dessa conta de forma repetível.
- Detectar quaisquer outros usuários que estejam marcados como superuser e removê-los da condição de superuser, preservando suas contas como usuários comuns quando isso for compatível com os dados e papéis existentes.
- Remover também privilégios de staff Django dos usuários despromovidos quando não forem necessários, para que a garantia não seja apenas numérica.
- Validar que existe um e somente um `is_superuser=True`, que corresponde ao email configurado.
- Registrar testes para cenário sem superuser, um superuser existente com email diferente e múltiplos superusers existentes.

A propriedade `role=admin` do domínio da aplicação não deve ser confundida com a flag Django `is_superuser`. O seed deve definir o acesso administrativo da aplicação e a conta superuser de forma explícita e compatível com as telas existentes.

## Testes e validação planejados

Criar ou atualizar testes para verificar:

1. execução inicial do seed e criação de todas as contas do cenário;
2. repetição sem duplicação;
3. senha comum aplicada a todas as contas de apresentação previstas;
4. formato e unicidade dos emails fictícios;
5. número de respostas suficiente para liberar cada dimensão de avaliação;
6. presença de conteúdo nas tabelas de negócio usadas nas funcionalidades demonstradas;
7. disponibilidade de dados para estados e escopos necessários nas telas;
8. ausência de envio de emails durante a geração do seed;
9. atualização fácil do email e da senha do superuser;
10. garantia de exatamente um superuser depois de cada execução;
11. recusa de execução destrutiva quando o banco não corresponde ao ambiente de apresentação confirmado.

Depois de executar o seed, validar a experiência navegando pelas telas dos quatro perfis e pelas telas de administração, resultados, moderação, convites, comunicação e relatórios, confirmando que os dados se apresentam de forma legível e coerente.

## Transição dos comandos atuais

Na implementação futura:

1. Catalogar os usos atuais de `seed_auth` e `seed_synthetic_data`, incluindo chamadas feitas por testes e instruções de desenvolvimento.
2. Implementar o comando unificado e adaptar os testes para exercitá-lo como entrada principal.
3. Decidir se os comandos antigos serão removidos ou mantidos temporariamente como wrappers de compatibilidade; evitar manter dois fluxos independentes que criem contas ou cenários diferentes.
4. Atualizar documentação, exemplos de execução e instruções do ambiente de demonstração.
5. Remover referências às credenciais antigas e aos emails que deixarem de pertencer ao cenário final.

## Critérios de conclusão

- Um único comando documentado cria ou reconstrói o cenário completo de apresentação.
- Dados, nomes, relações e mensagens são coerentes, fictícios e apropriados para uma apresentação de TCC.
- Os resultados que dependem do limiar atual podem ser consultados nas telas correspondentes.
- As funcionalidades existentes têm dados de demonstração suficientes para inspeção nos quatro perfis.
- Todas as contas de demonstração usam a senha comum `Trilha` e emails reservados não operacionais.
- O email e a senha do superuser podem ser definidos sem alterar arquivos de código.
- Cada execução deixa exatamente um usuário com `is_superuser=True` e valida essa condição.
- O processo não envia emails reais como efeito colateral do seed.
- Testes automatizados cobrem repetição, cobertura, configuração de credenciais e unicidade do superuser.
