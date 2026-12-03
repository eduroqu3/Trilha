# Produto TRILHA

## Objetivo e estado

O TRILHA apoia ciclos de escuta pedagógica para que percepções de estudantes ajudem escolas e educadores a refletir sobre a experiência de aprendizagem.

**Implementado:** landing page; cadastro inicial de escola e coordenação; login/logout; convite por email, ativação de conta; redefinição e troca de senha; edição de perfil; gestão básica da escola, incluindo desativação pelo responsável. **Ainda não implementado:** turmas, disciplinas, importação CSV, questionários, ciclos, respostas, moderação, agregações e devolutivas.

## Papéis e limites

- **Coordenação:** cria a escola no cadastro inicial, administra os dados da própria escola, pode convidar professores e alunos e desativar a escola. Não pode alterar vínculos nem elevar permissões fora dos fluxos autorizados.
- **Professor:** papel de conta disponível para convite/ativação; recursos de turmas, consulta de resultados e devolutivas dependem de funcionalidades futuras.
- **Aluno:** papel de conta disponível para convite/ativação; respostas a questionários e respectiva confirmação dependem de funcionalidades futuras.
- **Todos:** podem alterar apenas nome e sobrenome no próprio perfil e trocar a própria senha; status ativo, email verificado e escola ativa são condições de autenticação.

## Fluxos implementados

Cadastro inicial cria uma escola e uma conta de coordenação. A coordenação convida professor/aluno; o token de convite é armazenado como hash e expira em três dias. A ativação define senha e confirma o email. Login/logout, edição de perfil, alteração de senha e redefinição por link também estão disponíveis. A resposta de redefinição não revela se um email está cadastrado; o link tem validade limitada. A gestão da escola valida o responsável e usa POST/CSRF para atualizações e desativação.

As views verificam autenticação e escopo da escola conforme a ação; perfis não permitem alterar papel, escola ou permissões. A aplicação deve continuar validando sessão, autorização, dados e CSRF no servidor.

## Privacidade e evolução

As senhas usam o hash do Django e validadores de mínimo de oito caracteres, sem senhas comuns, numéricas ou muito semelhantes aos dados da conta. Logs de auditoria guardam ator, ação, objeto e resultado, sem registrar senhas, tokens ou conteúdo de respostas.

Questionários e respostas ainda não estão implementados. Quando forem desenvolvidos, separar a identidade de participação do conteúdo das respostas, publicar resultados somente acima do limiar mínimo definido e não prometer anonimato absoluto: contexto pode permitir inferências. Dados de teste devem ser sintéticos.

Importações CSV futuras devem apresentar prévia, duplicidades e erros por linha antes de gravar. Mantenha o monólito Django modular; filas, APIs, WebSockets ou microsserviços só entram com necessidade comprovada. Priorize velocidade hospedada: consultas sem redundância, conexões reutilizadas, estáticos comprimidos e observabilidade sem dados sensíveis.
