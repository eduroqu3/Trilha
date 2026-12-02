# Sistema interno TRILHA

## Objetivo e estado atual

O TRILHA apoia ciclos de escuta pedagógica para que percepções de estudantes ajudem escolas e educadores a refletir sobre a experiência de aprendizagem.

Implementado hoje: landing page, autenticação por email e senha, cadastro inicial de escola, convites, ativação, redefinição de senha e gestão básica da escola. Questionários, ciclos, respostas, agregações e devolutivas ainda são requisitos em implementação.

## Papéis e fluxo

- **Coordenação:** administra usuários e vínculos da escola; futuramente gerenciará turmas, disciplinas, importação CSV, questionários, ciclos, moderação e publicação.
- **Professor:** consulta vínculos e resultados autorizados e participa das devolutivas.
- **Aluno:** vê pendências, responde questionários disponíveis ao seu vínculo e recebe confirmação.
- **Todos:** podem atualizar o próprio perfil dentro dos limites do papel; ninguém eleva a própria permissão ou altera vínculos sem autorização.

Fluxo previsto: coordenação configura questionário e ciclo → estudantes respondem → usuários autorizados moderam e publicam resultados agregados → escola conduz devolutivas.

## Segurança e privacidade

Senhas usam o hash do Django e os validadores comuns de senha forte: mínimo de oito caracteres, bloqueio de senhas comuns, somente numéricas e muito semelhantes aos dados da conta. A mesma política vale para cadastro, ativação, redefinição e troca de senha. Recuperação usa link de uso único, validade limitada e resposta que não revela se o email existe. Contas podem ser ativadas, suspensas, desativadas e reativadas; desativação não apaga automaticamente histórico necessário.

O servidor valida sessão, permissões, escopo escolar, dados e CSRF. Participação (quem respondeu) deve ficar separada do conteúdo anônimo. Resultados só podem ser publicados após o limiar mínimo configurado; anonimato reduz associação direta, mas não elimina inferências por contexto. Auditoria registra ator, ação, objeto e resultado de operações sensíveis, sem senhas, tokens, segredos, respostas ou texto aberto.

Importação CSV deve apresentar prévia, duplicidades e erros por linha antes de gravar. Dados de teste são sintéticos. Migrations Django são a fonte de verdade do schema e o PostgreSQL autorizado é o Supabase Trilha via `DATABASE_URL`.

## Experiência e evolução

A interface deve informar carregamento, sucesso e erro de forma acessível, preservar teclado e não depender só de cor ou animação. O monólito Django continuará modular; novas filas, APIs, WebSockets ou microsserviços só entram diante de necessidade comprovada. Velocidade hospedada é prioridade: reduzir consultas redundantes, reutilizar conexões e manter estáticos comprimidos sem enfraquecer segurança ou privacidade.

Email transacional é enviado pelo backend SMTP nativo do Django tanto localmente quanto em produção, usando uma conta Gmail e senha de app mantida como segredo do ambiente. O servidor local reproduz o comportamento hospedado e usa `PUBLIC_BASE_URL` local para os links. O console existe apenas como configuração explícita para testes sem envio real. Convites e redefinições usam versões texto/HTML e logs técnicos mínimos sem destinatários, conteúdo, tokens ou credenciais. A conta remetente pode ser trocada somente pela configuração do ambiente.
