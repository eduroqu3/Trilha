# Sistema interno Trilha

## Objetivo

Apoiar ciclos de escuta pedagógica: estudantes compartilham percepções sobre as aulas, e coordenação e professores consultam resultados agregados para orientar conversas e melhorias.

## Tipos de usuários e telas

- **Coordenação:** painel; gestão de usuários da escola; turmas, disciplinas, professores, alunos e vínculos; importação CSV; questionários (criação, edição, cópia e prévia); ciclos de avaliação; moderação de respostas abertas; resultados e painéis de professores; devolutivas pedagógicas.
- **Professor:** painel com seus vínculos e resultados publicados disponíveis; lista e resposta a devolutivas pedagógicas.
- **Aluno:** painel de pendências; seleção e preenchimento de questionário; confirmação de envio.
- **Acesso e conta:** entrada, cadastro inicial de escola e troca de senha.

## Stack da aplicação

- Python 3.12 e Django 5.2.
- Templates Django, HTML, CSS e JavaScript.
- Tailwind CSS 4.3.5.
- Gunicorn e WhiteNoise para execução e arquivos estáticos.

## Banco de dados

- PostgreSQL hospedado no Supabase, conectado pela aplicação por `DATABASE_URL`.

## Anonimato

- O registro de participação identifica quem já respondeu; o conteúdo da avaliação é armazenado separadamente, sem relação técnica com o estudante.
- Os resultados são agregados e exibidos após publicação e atingido o limiar mínimo configurado pela escola.
- O anonimato técnico reduz a associação direta, mas não elimina possíveis inferências por contexto ou estilo de escrita.

## Fluxo de navegação

1. A pessoa entra no sistema e é direcionada conforme seu papel.
2. **Coordenação:** painel → gestão escolar, questionários e ciclos → moderação e publicação → consulta de resultados e devolutivas.
3. **Professor:** painel → consulta dos resultados disponíveis → leitura e resposta às devolutivas.
4. **Aluno:** painel de pendências → questionário do vínculo → envio → confirmação.
