# Plano para a documentação final do TRILHA

## Objetivo

Preparar a documentação final do TRILHA para que clientes e qualquer pessoa com acesso ao código possam compreender o produto, seus fluxos e sua implementação. A documentação deve refletir o sistema existente, usar linguagem clara e organizada e servir como referência estável.

Este arquivo é um plano para execução futura. Não substitui os guias atuais nem aplica as alterações descritas.

## Princípios editoriais

- Documentar comportamentos e componentes presentes no sistema.
- Orientar a leitura tanto para quem conhece o produto quanto para quem explora o código.
- Explicar os aspectos técnicos da aplicação em documentos próprios, sem pressupor contexto de desenvolvimento.
- Tratar a aplicação como sistema de apresentação de TCC e documentar o cenário de demonstração sem apresentá-lo como ambiente escolar real.
- Evitar histórico de implementação, registros de auditoria datados, tarefas futuras, pendências, especulações ou descrições de funcionalidades ausentes.
- Não expor credenciais, segredos ou dados pessoais.
- Atualizar uma descrição somente quando houver solicitação do usuário ou quando uma mudança no sistema tornar a documentação incoerente com a realidade.
- Manter README e documentos internos consistentes, usando links para evitar repetição extensa.

## Estrutura planejada para `docs/`

```text
docs/
├── README.md
├── visao-geral.md
├── perfis-e-permissoes.md
├── avaliacoes-e-resultados.md
├── gestao-escolar.md
├── comunicacao-e-notificacoes.md
├── arquitetura.md
├── dados-e-modelo.md
├── seguranca-e-privacidade.md
├── instalacao-e-configuracao.md
├── demonstracao-e-seeds.md
├── operacao-e-implantacao.md
└── mapa-de-navegacao.md
```

### Escopo de cada arquivo

| Arquivo | Conteúdo planejado |
|---|---|
| `README.md` | Índice da documentação, apresentação breve e indicações de leitura por assunto ou perfil. |
| `visao-geral.md` | Propósito do TRILHA, conceitos centrais, ciclo de uso e visão dos componentes da aplicação. |
| `perfis-e-permissoes.md` | Ações e informações disponíveis para administração da TRILHA, coordenação, professores e alunos. |
| `avaliacoes-e-resultados.md` | Avaliações docente e da coordenação; participação; escalas; anonimização conforme implementada; moderação; agregação; limiar de divulgação e exportações. |
| `gestao-escolar.md` | Cadastro e aprovação de escolas; usuários e convites; turmas; disciplinas; matrículas; vínculos de docência; ciclos e questionário. |
| `comunicacao-e-notificacoes.md` | Avisos e públicos destinatários; registro de leitura; devolutivas; emails e lembretes. |
| `arquitetura.md` | Tecnologias, organização do código, relação entre rotas, views, modelos e templates, arquivos estáticos e módulos principais. |
| `dados-e-modelo.md` | Entidades, relações, grupos de tabelas de negócio e papel das migrations e do Django na persistência. |
| `seguranca-e-privacidade.md` | Autenticação, autorização por perfil, contas e convites, proteção de dados, anonimização conforme implementada e uso responsável. |
| `instalacao-e-configuracao.md` | Requisitos, preparação do ambiente local, variáveis de configuração, instalação de dependências e execução da aplicação. |
| `demonstracao-e-seeds.md` | Preparação do cenário de apresentação de TCC, comando unificado de seed, contas fictícias, senha comum, cobertura das funcionalidades e configuração do email e da senha do único superuser. |
| `operacao-e-implantacao.md` | Hospedagem no Render, build, inicialização, banco PostgreSQL, email e rotina agendada de lembretes. |
| `mapa-de-navegacao.md` | Telas, seções e rotas funcionais organizadas por perfil, para facilitar a exploração do sistema e do código. |

## Conteúdo planejado para o `README.md` da raiz

O README da raiz será uma apresentação concisa do sistema e uma porta de entrada para os guias detalhados. A proposta de conteúdo é:

```markdown
# TRILHA — escuta que vira caminho

[Marca TRILHA]

> Sua experiência pode melhorar a próxima aula.

## Sobre o TRILHA

O TRILHA é uma aplicação web de escuta pedagógica. Estudantes participam de
avaliações de professores e da coordenação; os resultados são apresentados de
forma agregada conforme as permissões de cada perfil. A plataforma também reúne
recursos de gestão escolar, comunicação e acompanhamento pedagógico.

## Acesso

[Link para acessar o TRILHA]

O acesso à área interna requer uma conta ativa. O cadastro e a aprovação de
escolas, o envio de convites e a ativação de contas seguem os fluxos da aplicação.

## Demonstração para TCC

O repositório inclui um cenário de apresentação com contas e dados fictícios. Consulte
[Demonstração e seeds](docs/demonstracao-e-seeds.md) para conhecer as contas, a senha
comum e a configuração do usuário superuser.

## Funcionalidades

- Avaliações de professores e da coordenação.
- Resultados agregados, relatórios e exportações.
- Gestão de usuários, turmas, disciplinas, matrículas e ciclos.
- Moderação de comentários.
- Devolutivas pedagógicas entre coordenação e professores.
- Avisos direcionados a estudantes e lembretes por email.
- Recursos de administração da plataforma.

## Perfis de acesso

A aplicação oferece áreas específicas para administração da TRILHA, coordenação,
professores e alunos. Consulte [Perfis e permissões](docs/perfis-e-permissoes.md)
para conhecer o escopo de cada perfil.

## Tecnologias

- Python 3.12
- Django 5.2
- PostgreSQL
- Templates Django, HTML, CSS e JavaScript
- Render, Gunicorn e WhiteNoise

## Executar localmente

A aplicação requer Python 3.12 e uma conexão PostgreSQL configurada em
`DATABASE_URL`. As demais configurações necessárias ficam descritas no modelo
de ambiente e no guia de instalação.

1. Crie e ative um ambiente virtual.
2. Instale as dependências com `python -m pip install -r requirements.txt`.
3. Configure as variáveis de ambiente usando o arquivo de exemplo apropriado.
4. Inicie a aplicação com `python manage.py runserver --settings=config.settings.local`.

Consulte [Instalação e configuração](docs/instalacao-e-configuracao.md) antes de
configurar ou executar a aplicação.

## Documentação

A documentação do produto, dos perfis, das avaliações, da arquitetura, dos dados
e da operação está no diretório [`docs/`](docs/README.md).

## Organização do código

- `accounts/`: funcionalidades, regras de negócio, modelos e comandos da aplicação.
- `config/`: configuração Django, URLs principais e inicialização.
- `templates/`: páginas e emails renderizados pela aplicação.
- `static/`: estilos, scripts e imagens.
- `docs/`: documentação do TRILHA.

## Licença e contato

[Registrar a licença e o canal de contato oficial, quando definidos.]
```

Os campos entre colchetes são informações a confirmar durante a produção da documentação. Não devem ser preenchidos com dados inventados; se não houver informação oficial aplicável, ajustar a seção ou omiti-la.

## Plano de execução futura

1. Conferir o estado funcional e técnico do código, usando modelos, rotas, configurações, templates e serviços como referência.
2. Redigir os documentos de visão geral, perfis, avaliações, gestão escolar e comunicação.
3. Redigir os documentos de arquitetura, modelo de dados, segurança e privacidade, instalação, operação e navegação.
4. Documentar o cenário de demonstração, o seed unificado, as credenciais de apresentação e a configuração do único superuser depois da implementação correspondente.
5. Montar `docs/README.md` como índice e orientação de leitura.
6. Atualizar o README da raiz para apresentar o sistema e apontar para a documentação detalhada e para as instruções de demonstração.
7. Conferir descrições, comandos, nomes de variáveis e links em relação ao código atual.
8. Consolidar os conteúdos relevantes dos guias existentes na nova estrutura; remover os arquivos antigos somente após verificar que as informações pertinentes foram realocadas e que os links foram atualizados.

## Critérios de conclusão

- Cada funcionalidade descrita corresponde a algo presente no código.
- Os quatro perfis e seus escopos estão explicados de forma clara e consistente.
- O cenário de TCC, o seed disponível, a senha comum e a configuração do único superuser estão documentados conforme o comportamento implementado.
- Os documentos técnicos permitem compreender a arquitetura, o modelo de dados e os caminhos de execução.
- README, índice e guias têm links relativos válidos e conteúdo consistente.
- Comandos e variáveis documentados correspondem à configuração real.
- Não há histórico de trabalho, datas de auditoria, pendências, especulações ou funcionalidades ausentes.
- Não há segredos, credenciais, dados pessoais ou instruções que exponham ambientes.
