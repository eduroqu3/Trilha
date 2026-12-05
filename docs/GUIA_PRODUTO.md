# Guia de produto — TRILHA

O TRILHA é uma plataforma web em desenvolvimento para apoiar a escuta pedagógica.
Estudantes avaliam professores e a coordenação; professores e coordenação consultam
informações agregadas adequadas a seus perfis. O código cobre os principais fluxos,
mas nem todos estão validados em produção nem prontos para adoção ampla.

## Estado da interface interna

A área interna recebeu uma camada visual inspirada no sistema legado, preservando a
navegação lateral, as rotas e os textos funcionais atuais; a landing permanece fora
desse escopo, enquanto entrar, criar acesso e recuperar senha receberam tratamento
visual próprio. `python manage.py check` e a suíte completa passaram
(57 testes). Em 03/12/2026, o Render confirmou o deploy automático como `live`; a auditoria
hospedada revisitou fluxos de coordenação, professor e aluno. Coordenação e professor
carregaram painéis, gestão/resultados, comunicação, perfil e telas de criação/edição em
GET; o aluno carregou painel, questionário docente, avaliação da coordenação, avisos e
perfil. Nenhum formulário foi enviado, nenhum perfil alterado e nenhuma exclusão foi
confirmada.

Com autorização, o Supabase Trilha exclusivo para testes foi reposto pelo seed protegido:
33 tabelas públicas com registros sintéticos; 14 usuários de demonstração; seis
avaliações docentes com seis respostas cada (acima do limiar de cinco); e seis notas
agregadas da coordenação. O sétimo aluno fica sem participação e sem controle de espera,
para permitir a inspeção dos dois formulários sem reduzir os agregados. Verificações
confirmaram todos os questionários docentes liberados, os dois formulários acessíveis
por GET, nenhuma tabela vazia e nenhuma migration pendente. Schema e histórico de
migrations foram preservados; nenhum email foi enviado.

Em 04/12/2026 foram concluídas a administração de escolas, a gestão escolar completa e
as revisões de interface. O indicador geral da escola passou a considerar também as
avaliações docentes do ciclo ainda aberto, acompanhando os indicadores individuais
quando há pelo menos cinco respostas. Os termos visíveis foram padronizados em “ciclo”,
as telas de autenticação foram estilizadas e as listas, diálogos e campos de senha
receberam os ajustes de usabilidade descritos neste guia.

## Perfis

- **Aluno:** responde às avaliações vinculadas às próprias matrículas, consulta
  indicadores gerais liberados, acompanha avisos destinados a si e edita somente
  dados permitidos da própria conta. Não altera papel, matrícula ou turma.
- **Professor:** consulta apenas resultados agregados próprios, acompanha devolutivas
  e inclui alunos somente em turmas sob sua responsabilidade. Não vê respostas
  individuais, identidade de participantes, quem não respondeu nem resultados
  identificados de colegas; não altera papel, turmas, disciplinas ou permissões.
- **Coordenação:** administra a escola, organiza ciclos e questionários, modera
  comentários, consulta indicadores institucionais e mantém comunicação com
  professores e alunos. Não associa respostas anônimas a alunos nem altera a própria
  função pela tela de perfil.
- **Administrador:** modera os cadastros (aprova ou recusa), abre cada escola para
  ver detalhes e indicadores, ativa, desativa e remove o acesso, consulta as notas
  agregadas das escolas e usa o modo demonstrativo para entrar como qualquer conta
  durante a apresentação, com todas as ações daquela pessoa liberadas. É a única
  conta que pode alterar o próprio email de acesso.

## Avaliação docente

Formulário comum de cinco perguntas — clareza, organização, apoio à aprendizagem,
comunicação e avaliação geral — em escala de 1 a 5, com opção “Não se aplica” e
comentário opcional. Cada aluno responde uma vez por avaliação, vinculada à
combinação de professor, disciplina, turma e ciclo. Comentários passam por
moderação para ocultar conteúdo identificador, ofensivo ou impróprio.

## Avaliação da coordenação

Nota de 1 a 5, sem texto, com nova participação permitida após 90 dias. Elegibilidade
e nota são registros separados; a nota é agregada nos últimos 12 meses.

## Limiar de divulgação

Mínimo de **cinco respostas**. Aplica-se a resultados, perguntas, comentários,
filtros, comparações e exportações. Todo indicador deve informar ciclo, contexto e
quantidade; dados insuficientes devem ser ocultados e explicados. A média geral da
escola usa a pergunta geral das avaliações docentes liberadas no ciclo — não é nota
oficial nem avaliação individual de professor. Comparações exigem perguntas, escalas
e ciclos equivalentes; rankings não são conclusão principal.

## Anonimato

`EvaluationParticipation` relaciona aluno e avaliação apenas para controlar
participação única. Respostas, comentários e participações não têm chave relacional
entre si, nem campo de identidade nas tabelas de conteúdo. Isso não garante anonimato
absoluto: contexto, respostas singulares, texto livre identificador ou registros
externos permitem inferências. Comentários exigem moderação; nunca prometer anonimato
absoluto. Na avaliação da coordenação, elegibilidade e nota também são registros
separados.

## Relatórios e comunicação

Exportações atuais por avaliação: PDF para leitura resumida e CSV para análise
tabular; ambas respeitam permissões e limiar, sem identidades ou respostas
individuais. Incluir apenas comentários aprovados e sem dados pessoais. Devolutivas
são conversas privadas entre coordenação e professor. Avisos podem ir a todos os
alunos, a turmas ou a alunos selecionados, com registro de leitura. Emails
complementam informações internas e não devem conter notas, comentários privados ou
dados sensíveis. `python manage.py send_trilha_reminders` cobre abertura/encerramento
de avaliações, devolutivas pendentes, moderação e disponibilidade da avaliação da
coordenação; `--dry-run` apenas contabiliza destinatários. O cron `trilha-lembretes`
declarado no `render.yaml` executa o comando diariamente às 11h UTC, respeitando a
configuração de cada escola.

## Gestão escolar e cadastro

Usuários, turmas, disciplinas, vínculos, ciclos, convites, lembretes, avisos e
perguntas têm criação, edição e as ações de desativação/exclusão pertinentes. A
coordenação pode convidar professores e outras coordenações; a edição e a exclusão da
escola ficam restritas à coordenação que a criou. Ações destrutivas pedem confirmação
e preservam respostas, comentários e histórico sempre que esses registros existem.

O cadastro público de uma escola entra como pendente e inativo, com o email da
coordenação criadora ainda não confirmado. Após a aprovação, a escola é ativada e a
coordenação criadora recebe um link assinado, válido por três dias, para confirmar o
endereço. Credenciais corretas não liberam o primeiro acesso antes dessa confirmação;
o login informa que o email foi enviado. A abertura do link mostra uma página de
confirmação e só um envio explícito do formulário confirma o endereço. O link deixa de
ser aceito após o uso. Se o envio falhar, o acesso continua bloqueado e a administração
pode reenviar a confirmação no detalhe da escola. A recusa mantém o cadastro para
consulta e auditoria.
