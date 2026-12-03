# Guia de produto — TRILHA

O TRILHA é uma plataforma web em desenvolvimento para apoiar a escuta pedagógica.
Estudantes avaliam professores e a coordenação; professores e coordenação consultam
informações agregadas adequadas a seus perfis. O código cobre os principais fluxos,
mas nem todos estão validados em produção nem prontos para adoção ampla.

## Estado da interface interna

A área interna recebeu uma camada visual inspirada no sistema legado, preservando a
navegação lateral, as rotas e os textos funcionais atuais; landing e telas de
autenticação ficam fora desse escopo. `python manage.py check` e a suíte completa passaram
(47 testes). Em 03/12/2026, o Render confirmou o deploy automático como `live`; a auditoria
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
migrations foram preservados; nenhum email foi enviado. A página do aluno exibe o estado
“sem respostas suficientes” para o indicador geral da escola durante o período ainda
aberto; confirmar se esse bloqueio de ciclo é intencional antes de alterar a regra.

## Perfis

- **Aluno:** responde às avaliações vinculadas às próprias matrículas, consulta
  indicadores gerais liberados, acompanha avisos destinados a si e edita somente
  dados permitidos da própria conta. Não altera papel, matrícula ou turma.
- **Professor:** consulta apenas resultados agregados próprios, acompanha devolutivas
  e inclui alunos somente em turmas sob sua responsabilidade. Não vê respostas
  individuais, identidade de participantes, quem não respondeu nem resultados
  identificados de colegas; não altera papel, turmas, disciplinas ou permissões.
- **Coordenação:** administra a escola, organiza períodos e questionários, modera
  comentários, consulta indicadores institucionais e mantém comunicação com
  professores e alunos. Não associa respostas anônimas a alunos nem altera a própria
  função pela tela de perfil.

## Avaliação docente

Formulário comum de cinco perguntas — clareza, organização, apoio à aprendizagem,
comunicação e avaliação geral — em escala de 1 a 5, com opção “Não se aplica” e
comentário opcional. Cada aluno responde uma vez por avaliação, vinculada à
combinação de professor, disciplina, turma e período. Comentários passam por
moderação para ocultar conteúdo identificador, ofensivo ou impróprio.

## Avaliação da coordenação

Nota de 1 a 5, sem texto, com nova participação permitida após 90 dias. Elegibilidade
e nota são registros separados; a nota é agregada nos últimos 12 meses.

## Limiar de divulgação

Mínimo de **cinco respostas**. Aplica-se a resultados, perguntas, comentários,
filtros, comparações e exportações. Todo indicador deve informar período, contexto e
quantidade; dados insuficientes devem ser ocultados e explicados. A média geral da
escola usa a pergunta geral das avaliações docentes liberadas no período — não é nota
oficial nem avaliação individual de professor. Comparações exigem perguntas, escalas
e períodos equivalentes; rankings não são conclusão principal.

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
coordenação; `--dry-run` apenas contabiliza destinatários. Não há agendamento
recorrente declarado no `render.yaml`.
