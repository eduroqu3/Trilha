1. Conta admin superuser com:
	- [ ] Aprovação de cadastro das Escolas. Remoção de escolas. Visualização dos dados escolares;
	- [ ] Visualização simples das notas das escolas cadastradas e suas respectivas coordenações  em formato de lista.
	- [ ] Modo demonstrativo: Consegue, via menu próprio para isso, navegar entre as contas de cada escola sem precisar autenticar e assim, visualizar exatamente o que cada usuário visualiza. Ferramenta meramente demonstrativa, para agilizar apresentação.

2. Mudanças importantes - Funcionalidades e comportamentos do sistema:
	- [ ] Completar a gestão escolar das entidades e listas, validando e definindo a comunicação com o banco e seu comportamento. Garantir o CRUD completo para todas as entidades e funcionalidades: Usuários, Turmas, Disciplinas, Vínculos, Ciclos, Convites, Lembretes e etc. Avalie a pertinência da aplicação de Update e Delete em cada uma das entidades e cuide para não apagar dados e métricas importantes do banco. Objetivo: promover autonomia ao usuário sobre os itens da interface e comunicação com o banco de dados segura.
	- [ ] Validar o agendamento e o funcionamento dos lembretes por email. Implemente um fluxo simples e intuitivo. Estilize a mensagem de lembrete para email.
	- [ ] Investigar e corrigir o indicador geral da escola: ele aparece como insuficiente enquanto o período está aberto, embora os resultados docentes individuais já tenham seis respostas. Seu comportamento deve seguir aos indicadores dos docentes.
	- [ ] Opção de convidar como papel de coordenação. Entretanto, a edição e exclusão da escola só pode ser feita pelo coordenador que cadastrou/criou a escola.

3. Mudanças importante - Interface visual do sistema:
	- [ ] Aplicar em todas as listas um limite de altura ou de elementos, adicionando rolagem ou mudança de páginas a partir desse limite para manter a integridade da interface e navegação.
	- [ ] Adicione o símbolo do olho para a visualização da senha em TODOS os campos de senha do sistema, baseie-se no que já está aplicado no ecossistema da autenticação e repita para as demais áreas.
	- [ ] Estilize as telas do ecossistema de autenticação (entrar, criar acesso e recuperar senha) seguindo a identidade visual trilha, adicionando mais detalhamentos. Centralize a logo trilha no eixo horizontal.
	- [ ] Padronize termos para se referir a algo por toda a aplicação, por exemplo: "ciclo/período", mantenha só ciclo. Remova termos que não refletem o que existe de verdade, exemplo: "ciclos publicados", não existe publicação de ciclos propriamente dito.
	- [ ] O card de conta deve ser um retangulo, com a altura um pouco menor que a largura, assim como em docs\image.png. Remova a sombra verde do card de conta, mantenha-o da mesma largura do card de menu. Garanta que o conteúdo apareça em sua totalidade assim como agora
	- [ ] Renomeie o botão "Meu perfil" para "Perfil" no card de conta. adicione o botão "Escola" ao lado do botão "Perfil" no card de conta. Remova do menu os links de "Meu perfil" e "Dados da escola".
	- [ ] Botões que abrem conteúdo, como os de adição de turmas, disciplinas e vínculos, devem abrir o conteúdo em um card suspenso, com foco, no meio da tela. Não deve adicionar conteúdo na estrutura original da tela. Padrão aplicações web.
	- [ ] Filtros condicionais, como "Turmas" e "Alunos"  na área de avisos, devem aparecer somente quando o formulário atender a condição, nesse caso: "Turmas selecionadas" aparece o filtros por "Turmas", enquanto "Alunos selecionados" aparece o filtro por "Alunos"
	- [ ] Tela Questionário: Aumente os cards da tela para uma visualização mais ampla. Corrija a distribuição de texto do card "Leitura do instrumento" de forma que a descrição venha abaixo do tópico e não ao lado.


- Guia de Trabalho a ser respeitado na aplicação desse arquivo:
	- As pendências estão divididas em três etapas que devem ser feitas em uma só sessão quando o usuário pedir para implementar. 
	- Após o fim de cada etapa, rode todos os testes e garanta a integridade e funcionamento da aplicação. Rode a aplicação em servidor local e teste manualmente, garantindo que as funcionalidades e interfaces implantadas na etapa estejam de acordo com o pedido e com suas considerações. Só passe para a próxima etapa quando não for encontrado mais erros, inconsistências ou vulnerabilidades.
	- Não se limite somente aos erros relatados explicitamente nesse arquivo, busque por quaisquer outros problemas funcionais ou inconsistências visuais no projeto e corrija-os.