# Guia de produto — TRILHA

O TRILHA é uma plataforma web em desenvolvimento para apoiar a escuta pedagógica.
Estudantes avaliam professores e a coordenação; professores e coordenação consultam
informações agregadas adequadas a seus perfis. O código cobre os principais fluxos,
mas nem todos estão validados em produção nem prontos para adoção ampla.

## Estado da interface interna

A área interna recebeu uma camada visual inspirada no sistema legado, preservando a
navegação lateral, as rotas e os textos funcionais atuais; landing e telas de
autenticação ficam fora desse escopo. No workspace, `check` e a suíte completa passaram
(47 testes). A inspeção hospedada anterior, em 03/12/2026, navegou em telas dos três
perfis, mas o Render ainda servia o commit `9fadfce`; ela não validava a interface local.
Na ocasião, a base estava quase vazia e a navegação não enviou formulários nem alterou
registros. Depois, com autorização explícita, o Supabase Trilha de testes foi limpo e
repopulado pelo seed sintético protegido: as 33 tabelas públicas têm linhas, cada uma
das seis avaliações docentes tem seis respostas, e a avaliação agregada da coordenação
tem seis notas liberadas. Schema e histórico de migrations foram preservados; nenhum
email foi enviado. A validação visual hospedada dessa nova combinação ainda deve ser
feita após publicar o commit atual.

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
