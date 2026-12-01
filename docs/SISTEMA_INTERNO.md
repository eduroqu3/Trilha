# Sistema interno Trilha

## Objetivo

Apoiar ciclos de escuta pedagógica: estudantes compartilham percepções sobre as aulas, e coordenação e professores consultam resultados agregados para orientar conversas e melhorias.

## Tipos de usuários e telas

- **Coordenação:** painel; gestão de usuários da escola; turmas, disciplinas, professores, alunos e vínculos; importação CSV; questionários (criação, edição, cópia e prévia); ciclos de avaliação; moderação de respostas abertas; resultados e painéis de professores; devolutivas pedagógicas.
- **Professor:** painel com seus vínculos e resultados publicados disponíveis; lista e resposta a devolutivas pedagógicas; cadastro de alunos dentro do escopo de escola/turmas permitido.
- **Aluno:** painel de pendências; seleção e preenchimento de questionário; confirmação de envio.
- **Acesso e conta:** autenticação por email e senha; cadastro inicial de escola; recuperação e redefinição de senha por email.
- **Todos os usuários:** acesso à própria conta e edição das informações principais do perfil dentro do sistema. Os campos editáveis devem respeitar o papel e não permitir autoelevação de permissões nem alteração indevida de vínculos institucionais.

## Gestão de alunos e turmas

- A coordenação pode criar, editar, arquivar e organizar turmas, disciplinas, alunos, professores e vínculos entre eles.
- O professor pode cadastrar alunos e vinculá-los somente dentro do escopo de escola/turmas autorizado. O servidor valida a permissão e evita vínculos duplicados ou inválidos.
- A importação CSV deve oferecer prévia e validação antes de gravar, identificar duplicidades e apresentar erros por linha de forma acionável.
- Transferir ou desativar um aluno não deve corromper o histórico de participação nem permitir associar sua identidade ao conteúdo anônimo das avaliações.

## Autenticação e segurança de acesso

- A pessoa entra com email e senha; o cadastro inicial permite registrar uma escola e sua conta de coordenação.
- A recuperação de senha deve enviar ao email cadastrado um link com token de uso único e validade limitada. A resposta da tela não deve revelar se um email está cadastrado.
- A redefinição precisa funcionar de ponta a ponta com um serviço de envio de email configurável. Credenciais do serviço e demais segredos ficam em variáveis de ambiente, nunca no repositório.
- Senhas são armazenadas somente com os mecanismos de hash seguros do Django, nunca em texto puro.

## Ciclo de vida das contas

- A coordenação autorizada pode convidar professores e alunos da escola; a conta precisa verificar o email e concluir a ativação antes do primeiro acesso.
- O sistema distingue convites pendentes, contas ativas e contas desativadas. Usuários autorizados podem reenviar convites e suspender, desativar ou reativar contas.
- Desativar uma conta impede novos acessos sem apagar automaticamente os registros históricos necessários; retenção e exclusão definitiva devem respeitar as regras de privacidade e conservação de dados.
- Alterações de papel, escola e vínculos são restritas a usuários autorizados, validadas no servidor e registradas na trilha de auditoria.

## Notificações por email

- O serviço transacional de email é configurável; suas credenciais ficam em variáveis de ambiente. É usado para convites, verificação de email e recuperação de senha.
- O sistema pode enviar avisos de abertura e encerramento de ciclos, prazos e publicação de resultados ou devolutivas às pessoas pertinentes.
- Mensagens não incluem respostas de avaliações nem outros dados sensíveis; levam a pessoa ao sistema autenticado para consultar as informações.
- O sistema registra o estado de envio ou falha para diagnóstico, sem gravar credenciais ou conteúdo sensível nos logs.

## Interações sem recarregamento

- As ações disponíveis nas telas devem concluir sem recarga completa: enviar formulários, responder questionários, aplicar filtros, moderar respostas e atualizar dados devem atualizar a área pertinente da página.
- A interface apresenta estados de carregamento, sucesso e erro; o servidor continua responsável por validar dados, sessão, permissões e proteção CSRF.
- A interação assíncrona deve preservar navegação por teclado e feedback acessível, sem depender apenas de cor ou animação.

## Stack da aplicação

- Python 3.12 e Django 5.2.
- Templates Django, HTML, CSS e JavaScript.
- Tailwind CSS 4.3.5.
- Gunicorn e WhiteNoise para execução e arquivos estáticos.

## Banco de dados

- PostgreSQL hospedado no Supabase, conectado pelo Django por `DATABASE_URL`.
- Em desenvolvimento, a URL é carregada de `.env` (ignorado pelo Git); em implantação, deve vir do gerenciador de segredos do ambiente. Nunca incluir senha ou chave no código, navegador ou commit.
- Models e migrations do Django são a fonte versionada do schema da aplicação. O fluxo de conexão, verificação e administração está em `docs/CONEXAO_SUPABASE.md`.
- Verificação inicial em 01/12/2026: o projeto `Trilha` está ativo, mas ainda sem tabelas/migrations. Testes devem usar ambiente isolado e explicitamente autorizado; não consultar nem alterar outros projetos Supabase sem autorização do usuário.

## Trilha de auditoria

- Registrar ator, data/hora, ação, objeto afetado e resultado para operações sensíveis, como mudanças em contas/permissões, alunos/turmas/vínculos, questionários/ciclos, moderação e publicação de resultados.
- O acesso aos registros de auditoria é restrito a perfis autorizados; registros devem ser protegidos contra edição por usuários comuns e ter prazo de retenção definido.
- Não registrar senhas, tokens, segredos, respostas de avaliação ou texto de respostas abertas. Referências técnicas aos objetos bastam para rastrear a operação.

## Anonimato

- O registro de participação identifica quem já respondeu; o conteúdo da avaliação é armazenado separadamente, sem relação técnica com o estudante.
- Os resultados são agregados e exibidos após publicação e atingido o limiar mínimo configurado pela escola.
- O anonimato técnico reduz a associação direta, mas não elimina possíveis inferências por contexto ou estilo de escrita.

## Fluxo de navegação

1. A pessoa entra no sistema e é direcionada conforme seu papel.
2. **Coordenação:** painel → gestão escolar, questionários e ciclos → moderação e publicação → consulta de resultados e devolutivas.
3. **Professor:** painel → consulta dos resultados disponíveis → leitura e resposta às devolutivas.
4. **Aluno:** painel de pendências → questionário do vínculo → envio → confirmação.
