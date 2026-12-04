1. Conta admin superuser com:
	- [x] Aprovação de cadastro das Escolas. Remoção de escolas. Visualização dos dados escolares;
	- [x] O fluxo de aprovação de cadastro deve ser implementado de forma completa, com estado persistente específico de “pendente”. O painel administrativo deve permitir ativar/desativar escolas, e novos cadastros devem entrar em uma fila de aprovação antes de serem ativados.
	- [x] Visualização simples das notas das escolas cadastradas e suas respectivas coordenações  em formato de lista.
	- [x] Modo demonstrativo: Consegue, via menu próprio para isso, navegar entre as contas de cada escola sem precisar autenticar e assim, visualizar exatamente o que cada usuário visualiza. Ferramenta meramente demonstrativa, para agilizar apresentação.

2. Mudanças importantes - Funcionalidades e comportamentos do sistema:
	- [x] Completar a gestão escolar das entidades e listas, validando e definindo a comunicação com o banco e seu comportamento. Garantir o CRUD completo para todas as entidades e funcionalidades: Usuários, Turmas, Disciplinas, Vínculos, Ciclos, Convites, Lembretes e etc. Avalie a pertinência da aplicação de Update e Delete em cada uma das entidades e cuide para não apagar dados e métricas importantes do banco. Objetivo: promover autonomia ao usuário sobre os itens da interface e comunicação com o banco de dados segura.
	- [x] Validar o agendamento e o funcionamento dos lembretes por email. Implemente um fluxo simples e intuitivo. Estilize a mensagem de lembrete para email.
	- [x] Investigar e corrigir o indicador geral da escola: ele aparece como insuficiente enquanto o período está aberto, embora os resultados docentes individuais já tenham seis respostas. Seu comportamento deve seguir aos indicadores dos docentes.
	- [x] Opção de convidar como papel de coordenação. Entretanto, a edição e exclusão da escola só pode ser feita pelo coordenador que cadastrou/criou a escola.

3. Mudanças importante - Interface visual do sistema:
	- [x] Aplicar em todas as listas um limite de altura ou de elementos, adicionando rolagem ou mudança de páginas a partir desse limite para manter a integridade da interface e navegação.
	- [x] Adicione o símbolo do olho para a visualização da senha em TODOS os campos de senha do sistema, baseie-se no que já está aplicado no ecossistema da autenticação e repita para as demais áreas.
	- [x] Estilize as telas do ecossistema de autenticação (entrar, criar acesso e recuperar senha) seguindo a identidade visual trilha, adicionando mais detalhamentos. Centralize a logo trilha no eixo horizontal.
	- [x] Padronize termos para se referir a algo por toda a aplicação, por exemplo: "ciclo/período", mantenha só ciclo. Remova termos que não refletem o que existe de verdade, exemplo: "ciclos publicados", não existe publicação de ciclos propriamente dito.
	- [x] O card de conta deve ser um retangulo, com a altura um pouco menor que a largura, assim como em docs\image.png. Remova a sombra verde do card de conta, mantenha-o da mesma largura do card de menu. Garanta que o conteúdo apareça em sua totalidade assim como agora
	- [x] Renomeie o botão "Meu perfil" para "Perfil" no card de conta. adicione o botão "Escola" ao lado do botão "Perfil" no card de conta. Remova do menu os links de "Meu perfil" e "Dados da escola".
	- [x] Botões que abrem conteúdo, como os de adição de turmas, disciplinas e vínculos, devem abrir o conteúdo em um card suspenso, com foco, no meio da tela. Não deve adicionar conteúdo na estrutura original da tela. Padrão aplicações web.
	- [x] Filtros condicionais, como "Turmas" e "Alunos"  na área de avisos, devem aparecer somente quando o formulário atender a condição, nesse caso: "Turmas selecionadas" aparece o filtros por "Turmas", enquanto "Alunos selecionados" aparece o filtro por "Alunos"
	- [x] Tela Questionário: Aumente os cards da tela para uma visualização mais ampla. Corrija a distribuição de texto do card "Leitura do instrumento" de forma que a descrição venha abaixo do tópico e não ao lado.

4. Pendências detectadas durante esta rodada (todas corrigidas):
	- [x] O comando de lembretes existia, mas não tinha tarefa agendada no Render. Foi incluído o cron `trilha-lembretes` no `render.yaml`, com execução diária às 11h UTC e as variáveis exigidas pelo settings de produção.
	- [x] A documentação ainda descrevia o card de conta como quadrado, o menu antigo, 47/52 testes e a ausência de agendamento. `GUIA_TECNICO.md`, `GUIA_PRODUTO.md` e `README.md` foram alinhados ao estado atual.
	- [x] A prévia do email de lembrete usava um ciclo e uma data fixos. Agora ela busca o próximo ciclo real da escola e o link do painel pela rota nomeada.
	- [x] O botão de mostrar/ocultar senha não anunciava o estado inicial para tecnologias assistivas. Foi adicionado `aria-pressed="false"` e o script recebeu versão de cache.
	- [x] O comando de lembretes mantinha um import não utilizado (`Q`), removido.
	- [x] O `autofocus` no email do login rolava a tela para o formulário no mobile, escondendo a logo centralizada. O atributo foi removido para manter a abertura no topo da página.
	- [x] A suíte foi ampliada para cobrir aprovação/recusa de escolas, modo demonstrativo, CRUD, indicador geral e lembretes; os 57 testes passam.

5. Pendências essenciais em aberto:
	Nenhuma pendência essencial conhecida no escopo deste arquivo.

6. Evoluções opcionais (não bloqueiam o uso atual):
	- Enviar email automático ao administrador quando um novo cadastro de escola entrar na fila e avisar a coordenação quando a escola for aprovada ou recusada.
	- Validar formalmente acessibilidade e layout em 360 px, incluindo leitores de tela e navegação somente por teclado.
	- Habilitar e testar políticas de RLS no Supabase antes de qualquer acesso direto pelo navegador; hoje o backend Django é o único cliente do banco.
	- Ampliar filtros e comparações institucionais entre ciclos e turmas depois de validar o uso com escolas reais.
	- Acompanhar o cron no Render após o primeiro deploy, conferindo `last_reminder_run_at` e os registros de entrega de email.

- Guia de Trabalho a ser respeitado na aplicação desse arquivo:
	- As pendências estão divididas em três etapas que devem ser feitas em uma só sessão quando o usuário pedir para implementar. Aplique tudo o que foi pedido, você tem acesso a todos os conectores necessários e ao navegador do usuário.
	- Você tem permissão de editar o banco de dados supabase conectado livremente, mesmo ações destrutivas, por ser um banco para testes, assim como documentado em docs\GUIA_TECNICO.md. Portanto, teste diretamente por ele.
	- Após o fim de cada etapa, rode todos os testes e garanta a integridade e funcionamento da aplicação. Rode a aplicação em servidor local e teste manualmente, garantindo que as funcionalidades e interfaces implantadas na etapa estejam de acordo com o pedido e com suas considerações. Só passe para a próxima etapa quando não for encontrado mais erros, inconsistências ou vulnerabilidades.
	- Não se limite somente aos erros relatados explicitamente nesse arquivo, busque por quaisquer outros problemas funcionais ou inconsistências visuais no projeto e corrija-os.
	- Busque sempre a otimização do sistema e produtividade do usuário, pensando na velocidade da aplicação rodando hospedada.
	- Trabalhe eficientemente e só pare quando tiver completado todas as pendências e não forem encontradas novas, e quando tiver a garantia de que o sistema está funcionando localmente.
