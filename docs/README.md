# Documentação da TRILHA

Esta pasta reúne toda a documentação do projeto, separada por público. O [README da raiz](../README.md) apresenta o produto e o guia de instalação local; os detalhes vivem aqui.

## Por onde começar

| Você quer | Comece por | Depois |
| --- | --- | --- |
| Entender o produto | [Visão do produto](produto/visao-do-produto.md) | [Privacidade e anonimato](produto/privacidade-e-anonimato.md) |
| Usar a plataforma no seu perfil | [Guia do aluno](uso/guia-do-aluno.md), [do professor](uso/guia-do-professor.md), [da coordenação](uso/guia-da-coordenacao.md) ou [do administrador](uso/guia-do-administrador.md) | [Perguntas frequentes](uso/perguntas-frequentes.md) |
| Instalar e rodar o projeto | [README da raiz](../README.md#instalação-local) | [Desenvolvimento](tecnico/desenvolvimento.md) |
| Entender a arquitetura | [Arquitetura](tecnico/arquitetura.md) | [Modelo de dados](tecnico/modelo-de-dados.md) |
| Operar o ambiente publicado | [Operação](tecnico/operacao.md) | [Emails](tecnico/emails.md) |

## Mapa da documentação

### Produto

- [Visão do produto](produto/visao-do-produto.md) — problema, proposta, princípios, perfis e limites de escopo.
- [Privacidade e anonimato](produto/privacidade-e-anonimato.md) — o que é registrado, limiar de divulgação, moderação e limites do anonimato.

### Uso

- [Guia do aluno](uso/guia-do-aluno.md) — responder avaliações, ler avisos e cuidar da conta.
- [Guia do professor](uso/guia-do-professor.md) — resultados agregados, devolutivas e turmas.
- [Guia da coordenação](uso/guia-da-coordenacao.md) — pessoas, estrutura, ciclos, resultados, moderação e avisos.
- [Guia do administrador](uso/guia-do-administrador.md) — cadastros de escolas, gestão de acessos e modo demonstrativo.
- [Perguntas frequentes](uso/perguntas-frequentes.md) — respostas curtas com links para o guia completo.

### Técnico

- [Arquitetura](tecnico/arquitetura.md) — stack, camadas, módulos, configurações e segurança.
- [Modelo de dados](tecnico/modelo-de-dados.md) — entidades, relacionamentos, anonimato, migrações e RLS.
- [Emails](tecnico/emails.md) — envio transacional, tipos de aviso e regras de privacidade.
- [Operação](tecnico/operacao.md) — variáveis de ambiente, deploy, migrações, seed e monitoramento.
- [Desenvolvimento](tecnico/desenvolvimento.md) — ambiente local, testes e convenções de código.

## Convenções

- Os guias de uso falam com quem usa a plataforma e evitam termos de programação.
- Os documentos técnicos descrevem o comportamento do código atual e citam os arquivos de origem.
- Links entre documentos são relativos, então funcionam no GitHub e em qualquer editor local.
