# Sistema interno TRILHA — requisitos

## Objetivo e estado

Apoiar ciclos de escuta pedagógica: percepções de estudantes ajudam escolas e educadores a refletir sobre a experiência de aprendizagem. **Estado atual:** o repositório implementa a landing page; autenticação, API e sistema interno ainda são requisitos, não funcionalidades disponíveis.

## Papéis e fluxos

- **Coordenação:** administra usuários e vínculos da escola, turmas, disciplinas, professores e alunos; importa CSV com prévia e validação; cria, edita, copia e revisa questionários; gerencia ciclos, modera respostas abertas e publica resultados agregados e devolutivas pedagógicas.
- **Professor:** consulta vínculos e resultados publicados autorizados, acompanha/responde devolutivas e pode cadastrar alunos somente dentro do escopo de escola/turmas permitido.
- **Aluno:** vê pendências, responde o questionário do vínculo e recebe confirmação de envio.
- **Todos:** acessam e atualizam dados principais do próprio perfil. Campos editáveis respeitam o papel; ninguém pode elevar as próprias permissões ou alterar vínculos institucionais sem autorização.

Fluxo principal: coordenação configura questionários e ciclos → estudantes respondem → usuários autorizados moderam/publicam resultados agregados → professores e coordenação consultam resultados e conduzem devolutivas. Alunos só respondem questionários disponíveis para seus vínculos.

## Contas, segurança e email

- Cadastro inicial cria a escola e a conta de coordenação. Coordenação autorizada pode convidar professores e alunos; convite exige verificação de email e ativação.
- Autenticação por email e senha; senhas usam o hash seguro do Django. Recuperação envia link de uso único e validade limitada. A resposta não revela se o email está cadastrado.
- Contas distinguem convite pendente, ativa e desativada. Ações autorizadas podem reenviar convite, suspender, desativar ou reativar; desativar bloqueia acesso sem apagar automaticamente o histórico necessário.
- Email transacional configurável para convites, verificação, recuperação e avisos de ciclos/prazos/resultados. Mensagens não incluem respostas ou dados sensíveis; logs registram apenas estado de envio/falha, sem credenciais nem conteúdo sensível.

## Gestão, privacidade e auditoria

- Servidor valida permissões, escopo escolar, dados CSV e vínculos; importação mostra prévia, duplicidades e erros por linha antes de gravar.
- Transferir ou desativar aluno preserva histórico e não associa sua identidade ao conteúdo anônimo das avaliações.
- Registro de participação (quem respondeu) é separado do conteúdo da resposta. Resultados só são agregados e publicados após o limiar mínimo configurado pela escola. O anonimato reduz associação direta, mas não elimina inferências por contexto ou escrita.
- Auditoria registra ator, data/hora, ação, objeto e resultado para operações sensíveis (contas/permissões, vínculos, questionários/ciclos, moderação e publicação). Acesso é restrito e retenção definida. Nunca registrar senhas, tokens, segredos, respostas ou texto aberto.

## Experiência e arquitetura

- Ações do sistema devem atualizar a área pertinente sem recarga completa. Exiba carregamento, sucesso e erro de forma acessível; preserve teclado e feedback não dependente só de cor/animação.
- O servidor sempre valida sessão, permissões, dados e CSRF.
- Stack prevista: Python 3.12, Django 5.2, templates Django, HTML/CSS/JavaScript, Tailwind CSS 4.3.5, Gunicorn e WhiteNoise.
- Banco PostgreSQL no projeto Supabase **Trilha**, via `DATABASE_URL`. `.env` local é ignorado pelo Git; produção usa cofre de segredos. Migrations Django versionadas são a fonte de verdade. Detalhes de conexão/operação: `docs/CONEXAO_SUPABASE.md`.
