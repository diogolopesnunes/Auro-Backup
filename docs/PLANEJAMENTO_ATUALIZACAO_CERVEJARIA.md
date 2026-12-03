# Planejamento da atualização do Auro — Sistema de gestão de cervejaria

**Status:** planejamento funcional e técnico; nenhuma funcionalidade foi implementada neste documento.  
**Repositório:** `diogolopesnunes/Auro-Backup`  
**Branch de destino:** `reconstrucao-banco-auro`

## 1. Objetivo e escopo

Transformar o Auro em um sistema de gestão operacional para uma cervejaria/bar, com três áreas principais:

1. **Cadastro e manutenção de produtos** comercializados.
2. **Gerenciamento de comandas** por funcionários, incluindo lançamento de itens e cálculo dos valores.
3. **Área de consulta do cliente**, em que o próprio cliente acompanha sua comanda, sem realizar pedidos ou alterar informações.

A aplicação existente utiliza Python/Flask e Firebird. A proposta é manter essa base tecnológica inicialmente, mas separar o novo domínio comercial das tabelas antigas do Auro relacionadas a empréstimos, taxas e movimentações financeiras.

Este documento é uma especificação para orientar decisões e implementação futura. Não representa código implementado, DDL executado ou validação operacional.

## 2. Perfis e permissões

### 2.1. Administrador

- Cadastrar, editar, ativar e desativar produtos.
- Consultar todas as comandas.
- Abrir, editar e encerrar comandas.
- Consultar histórico de comandas.
- Consultar os funcionários responsáveis pelos atendimentos.
- Ter acesso às funcionalidades administrativas autorizadas.

### 2.2. Funcionário

- Consultar produtos ativos.
- Abrir comandas.
- Identificar cliente e mesa, quando aplicável.
- Adicionar produtos e ajustar quantidades.
- Remover lançamentos conforme as regras de auditoria.
- Consultar e encerrar comandas conforme sua permissão.
- Gerar ou apresentar o código/QR Code de consulta ao cliente.

### 2.3. Cliente

- Acessar a área pública de acompanhamento.
- Informar o código individual de consulta ou utilizar o QR Code.
- Visualizar os itens, quantidades, preços unitários, subtotais e total.
- Consultar a situação da comanda.
- Não cadastrar pedidos, adicionar/remover itens, alterar quantidades, editar dados ou encerrar a comanda.

O acesso do cliente deve ser somente de leitura, garantido no backend e não apenas pela interface.

## 3. Cadastro de produtos

### 3.1. Dados do produto

| Campo | Obrigatório | Descrição |
|---|---|---|
| `id_produto` | Sim, automático | Identificador único |
| `nome` | Sim | Nome comercial |
| `preco` | Sim | Preço de venda por unidade |
| `descricao` | Não | Detalhes do produto |
| `imagem` | Não | Caminho/identificador da imagem armazenada |
| `situacao` | Sim, automático | Produto ativo ou inativo |
| `data_cadastro` | Sim, automático | Data e hora do cadastro |

### 3.2. Funcionalidades

- Cadastrar produto com nome e preço.
- Informar descrição e imagem opcionalmente.
- Editar os dados do produto.
- Listar e pesquisar produtos por nome.
- Ativar ou desativar produtos.
- Exibir somente produtos ativos na tela de lançamento de itens.
- Validar campos obrigatórios e valores monetários.

Produtos que já tenham sido utilizados em comandas não devem ser excluídos fisicamente. A desativação preserva o histórico e impede novos lançamentos.

As imagens devem ser armazenadas no sistema de arquivos/armazenamento de mídia do servidor. O banco guarda somente o caminho ou identificador, não o arquivo binário, salvo decisão técnica futura em contrário. Validar extensão, tipo real, tamanho e nome do arquivo enviado.

### 3.3. Exemplos ilustrativos

Os preços abaixo são exemplos para demonstrar o funcionamento, não uma tabela de preços recomendada:

| Produto | Descrição | Preço unitário |
|---|---|---:|
| Heineken 600 ml | Cerveja long neck não; garrafa de 600 ml | R$ 18,90 |
| Original 600 ml | Cerveja em garrafa de 600 ml | R$ 14,50 |
| Brahma Chopp 600 ml | Cerveja em garrafa de 600 ml | R$ 12,00 |
| Coca-Cola 350 ml | Refrigerante em lata | R$ 6,00 |

## 4. Gerenciamento de comandas

Uma comanda representa o consumo de um cliente ou grupo. Ela é aberta por um funcionário, recebe lançamentos durante o atendimento e é encerrada quando o atendimento termina.

### 4.1. Abertura

Dados propostos:

| Campo | Obrigatório | Descrição |
|---|---|---|
| `id_comanda` | Sim, automático | Identificador interno |
| `numero` | Sim, automático | Número legível e único da comanda |
| `cliente` | Não | Nome ou identificação informada |
| `mesa` | Não | Número/identificação da mesa |
| `id_funcionario` | Sim | Funcionário responsável pela abertura |
| `data_abertura` | Sim, automático | Data e hora da abertura |
| `data_fechamento` | Não | Preenchida ao encerrar |
| `situacao` | Sim, automático | Aberta, fechada ou cancelada |

O cliente não precisa possuir cadastro prévio. O nome pode ser registrado apenas para facilitar a identificação operacional. O nome não será credencial de acesso à consulta pública.

### 4.2. Inclusão de produtos

- A tela de lançamento lista produtos ativos, com nome, imagem (quando houver) e preço.
- Ao selecionar um produto pela primeira vez, inserir um item com quantidade inicial 1.
- Se o mesmo produto, com o mesmo preço unitário vigente, for selecionado novamente na mesma comanda, aumentar sua quantidade.
- Permitir aumentar/diminuir a quantidade e remover um item, respeitando quantidade mínima 1 ou removendo explicitamente o lançamento.
- Mostrar o preço unitário e subtotal de cada item.
- Atualizar o total da comanda após cada operação.
- Registrar o funcionário que realizou a alteração.

A regra de agrupamento por produto deve considerar o preço unitário registrado. Se o preço de catálogo mudar durante uma comanda, novos lançamentos devem seguir uma regra explícita: recomenda-se criar uma nova linha para o mesmo produto quando o preço unitário for diferente, sem reescrever o preço de itens já lançados.

### 4.3. Cálculos

Para cada item:

`subtotal_item = quantidade × valor_unitario`

Total da comanda:

`total_comanda = soma dos subtotais dos itens válidos da comanda`

Exemplo:

| Produto | Quantidade | Valor unitário | Subtotal |
|---|---:|---:|---:|
| Heineken 600 ml | 3 | R$ 18,90 | R$ 56,70 |
| Original 600 ml | 2 | R$ 14,50 | R$ 29,00 |
| Coca-Cola 350 ml | 1 | R$ 6,00 | R$ 6,00 |
| **Total** | **6** |  | **R$ 91,70** |

Se João pedir mais uma Heineken:

- Quantidade de Heineken: 3 → 4.
- Subtotal de Heineken: R$ 56,70 → R$ 75,60.
- Total da comanda: R$ 91,70 → R$ 110,60.

Os cálculos devem usar tipos decimais/NUMERIC no backend e no banco, nunca ponto flutuante binário para valores monetários.

### 4.4. Histórico de preços

O valor unitário deve ser copiado do cadastro do produto para o registro do item no momento do lançamento.

Exemplo: se uma Heineken custava R$ 18,90 quando foi lançada e o preço de catálogo posteriormente mudar para R$ 20,00, o item antigo continuará custando R$ 18,90.

Isso preserva o histórico financeiro e impede que uma alteração no catálogo modifique comandas existentes.

### 4.5. Consulta e encerramento

Listagem de comandas abertas deve apresentar:

- Número da comanda.
- Cliente e mesa, quando informados.
- Data/hora de abertura.
- Funcionário responsável.
- Quantidade de itens.
- Total acumulado.
- Situação.

Comandas encerradas devem continuar disponíveis no histórico, com todos os itens e preços praticados.

Estados propostos:

| Estado | Comportamento |
|---|---|
| Aberta | Aceita lançamentos e alterações autorizadas |
| Fechada | Não aceita novos lançamentos ou alterações comuns |
| Cancelada | Não aceita lançamentos; permanece no histórico |

O encerramento deve registrar data/hora e funcionário responsável. O fechamento financeiro/pagamento não foi detalhado ainda e é uma decisão pendente (ver seção 10).

## 5. Área do cliente — acompanhamento da própria comanda

### 5.1. Recomendação de acesso

Criar uma área pública separada da interface administrativa, otimizada para celular. O cliente acessa uma página de consulta e informa um **código individual, aleatório e imprevisível**, ou lê um QR Code que contém esse código.

Não utilizar somente o nome do cliente como mecanismo de acesso. Nomes podem se repetir e são fáceis de adivinhar; permitir consulta por nome poderia expor o consumo de outra pessoa.

O nome pode continuar sendo exibido como informação auxiliar, mas não como segredo/autorização.

### 5.2. Fluxo de utilização

1. Funcionário abre uma comanda no sistema.
2. Backend gera um código de consulta único e aleatório.
3. Sistema associa o código à comanda.
4. A interface administrativa apresenta o código e um QR Code correspondente.
5. Funcionário entrega o QR Code ao cliente ou informa o código.
6. Cliente abre a área de acompanhamento pelo celular.
7. Cliente lê o QR Code ou digita o código.
8. Backend valida o código e retorna somente os dados permitidos daquela comanda.
9. Cliente acompanha os itens e o total enquanto a comanda estiver disponível.

O QR Code pode ser impresso, exibido na tela do funcionário ou disponibilizado em um cartão/identificador da mesa. O código não deve ser sequencial nem derivado diretamente do número da comanda.

### 5.3. Informações exibidas

- Número da comanda.
- Nome/identificação do cliente, se informado.
- Mesa, se informada.
- Situação: aberta, fechada ou cancelada.
- Lista de produtos.
- Quantidade de cada produto.
- Valor unitário histórico.
- Subtotal de cada produto.
- Total acumulado.
- Horário de abertura e, quando encerrada, de fechamento.

Exemplo de tela:

**Comanda #0042 — Aberta**

Cliente: João | Mesa: 08

| Produto | Quantidade | Unitário | Subtotal |
|---|---:|---:|---:|
| Heineken 600 ml | 3 | R$ 18,90 | R$ 56,70 |
| Original 600 ml | 2 | R$ 14,50 | R$ 29,00 |
| Coca-Cola 350 ml | 1 | R$ 6,00 | R$ 6,00 |
| **Total** | **6** |  | **R$ 91,70** |

O exemplo é ilustrativo e não representa dados reais de uma venda.

### 5.4. Limites da área do cliente

A área do cliente será exclusivamente de consulta. Não deve oferecer:

- Adicionar produtos.
- Remover produtos.
- Alterar quantidades.
- Alterar preços.
- Alterar nome/mesa.
- Encerrar ou cancelar comanda.
- Acessar comandas de terceiros.
- Consultar dados internos do funcionário ou informações administrativas.

As restrições devem existir também nas rotas do backend. Ocultar botões no frontend não é controle de autorização suficiente.

### 5.5. Proteção do código de consulta

- Gerar código com fonte criptograficamente segura e entropia suficiente.
- Garantir unicidade no banco.
- Preferencialmente armazenar somente o hash do código; apresentar o código original apenas no momento da geração.
- Validar o código no backend em cada consulta.
- Aplicar limitação de tentativas e proteção contra enumeração/força bruta.
- Não incluir nome, CPF, telefone ou outros dados pessoais no QR Code.
- Não registrar o código original em logs.
- Invalidar o código ao fechar ou cancelar a comanda, conforme política definida.
- Considerar opção de revogar e gerar outro código caso o cliente perca o acesso.
- Retornar somente os campos necessários à consulta pública.

O código funciona como uma credencial de acesso do tipo *bearer*: quem o possui pode consultar a comanda correspondente. Por isso, deve ser tratado como segredo.

### 5.6. Atualização dos dados na tela

Para a primeira versão, recomenda-se consulta periódica à API (polling), por exemplo a cada 5 segundos enquanto a página estiver visível.

Fluxo:

1. Frontend solicita os dados da comanda.
2. Backend valida o código e consulta o Firebird.
3. Backend retorna os dados públicos permitidos.
4. Frontend atualiza itens e valores.
5. Processo se repete enquanto a página estiver aberta.

Essa abordagem é mais simples de operar inicialmente do que WebSockets. WebSockets podem ser avaliados futuramente se a necessidade de atualização instantânea justificar a complexidade adicional.

Quando a comanda for fechada ou cancelada, a tela deve refletir a situação final e parar as atualizações frequentes.

## 6. Modelo de dados proposto

As três tabelas principais do novo domínio são:

### 6.1. PRODUTO

| Campo proposto | Tipo conceitual | Observação |
|---|---|---|
| `id_produto` | Inteiro/identity | PK |
| `nome` | Texto | Obrigatório |
| `preco` | NUMERIC(12,2) | Obrigatório, não negativo |
| `descricao` | Texto | Opcional |
| `imagem` | Texto | Caminho/identificador opcional |
| `situacao` | Domínio/booleano | Ativo ou inativo |
| `data_cadastro` | Timestamp | Automático |

### 6.2. COMANDA

| Campo proposto | Tipo conceitual | Observação |
|---|---|---|
| `id_comanda` | Inteiro/identity | PK |
| `numero` | Inteiro ou texto curto | Identificador legível, único conforme política |
| `cliente` | Texto | Opcional |
| `mesa` | Texto curto | Opcional |
| `id_funcionario` | Inteiro | FK para o usuário/funcionário existente |
| `data_abertura` | Timestamp | Obrigatório |
| `data_fechamento` | Timestamp | Nulo enquanto aberta |
| `situacao` | Domínio | Aberta, fechada ou cancelada |
| `codigo_consulta_hash` | Texto/binário | Hash do código público; único |
| `data_ultima_atualizacao` | Timestamp | Opcional, útil para exibição/controle |
| `total` | NUMERIC(12,2) | Opcional como valor armazenado/cache; soma dos itens é a fonte de verdade |

O código original de consulta não deve ser armazenado em texto puro. Caso seja necessário permitir revogação e reemissão, atualizar o hash e a data correspondente.

### 6.3. COMANDA_ITEM

| Campo proposto | Tipo conceitual | Observação |
|---|---|---|
| `id_comanda_item` | Inteiro/identity | PK |
| `id_comanda` | Inteiro | FK para COMANDA |
| `id_produto` | Inteiro | FK para PRODUTO |
| `quantidade` | Inteiro positivo | Quantidade lançada |
| `valor_unitario` | NUMERIC(12,2) | Cópia do preço no momento do lançamento |
| `valor_total` | NUMERIC(12,2) | Quantidade × valor unitário |

A tabela de itens é necessária para representar a relação N:N entre comandas e produtos, registrando também quantidade e preço histórico.

### 6.4. Relacionamentos

```text
USUARIO/FUNCIONARIO 1 ───── N COMANDA
COMANDA              1 ───── N COMANDA_ITEM
PRODUTO              1 ───── N COMANDA_ITEM
```

O relacionamento com `USUARIO` deve ser adaptado ao modelo de autenticação/perfis que permanecer no projeto. Não criar uma tabela duplicada de funcionários sem necessidade.

### 6.5. Integridade e transações

- Chaves estrangeiras para os relacionamentos.
- Restrições para preço não negativo e quantidade positiva.
- Código de consulta com restrição de unicidade.
- Operações de lançamento/alteração e atualização do total dentro de transação.
- Não permitir alterações em itens de comandas fechadas/canceladas.
- Evitar exclusão física de produtos usados em históricos.
- O total deve ser calculado a partir dos itens; se houver coluna total persistida por desempenho, atualizá-la na mesma transação e tratá-la como valor derivado, não como fonte independente.

## 7. Regras de negócio consolidadas

1. Produto exige nome e preço.
2. Descrição e imagem são opcionais.
3. Preço não pode ser negativo.
4. Quantidade deve ser maior que zero.
5. Somente produtos ativos podem ser lançados.
6. Comanda deve ser aberta antes de receber itens.
7. Comanda fechada ou cancelada não recebe novos lançamentos.
8. Preço unitário é copiado para o item no momento do lançamento.
9. Subtotal do item é quantidade × preço unitário.
10. Total da comanda é a soma dos subtotais válidos.
11. Repetir a seleção do mesmo produto e mesmo preço pode incrementar a quantidade do item existente.
12. Se o preço unitário for diferente, manter linha separada para preservar o preço praticado.
13. Alterações relevantes devem registrar funcionário, data/hora e ação.
14. Cliente possui acesso somente de leitura à sua comanda por código individual.
15. Nome do cliente não é credencial de acesso.
16. Código público deve ser aleatório, protegido e revogável.
17. A API pública não expõe dados internos ou informações de outras comandas.
18. Valores monetários são calculados com precisão decimal e persistidos em NUMERIC/DECIMAL.

## 8. Telas planejadas

### Área administrativa/funcionários

1. **Dashboard:** resumo operacional, comandas abertas e indicadores básicos.
2. **Produtos:** listagem, pesquisa, cadastro, edição e ativação/desativação.
3. **Comandas:** listagem de abertas, abertura de nova comanda e acesso aos detalhes.
4. **Detalhes da comanda:** produtos disponíveis, lançamentos, quantidades, subtotais, total e ações permitidas.
5. **Histórico:** consulta de comandas fechadas/canceladas e seus itens.
6. **Acesso do cliente:** exibição do código/QR Code e opção de revogação/geração de novo código, se autorizada.

### Área pública do cliente

1. **Consulta:** campo para inserir código ou instrução para ler QR Code.
2. **Comanda:** resumo e lista de itens, quantidades, preços e total.
3. **Situação final:** indicação de comanda fechada/cancelada, quando aplicável.

A área pública deve ser responsiva e priorizar uso em celulares.

## 9. Etapas sugeridas de desenvolvimento

### Etapa 1 — Fundação e produtos

- Revisar autenticação e permissões existentes.
- Definir a estrutura final das tabelas comerciais.
- Criar cadastro/listagem/edição de produtos.
- Implementar upload e validação de imagens.
- Implementar ativação/desativação.

### Etapa 2 — Comandas e itens

- Implementar abertura de comandas.
- Implementar listagem e detalhes.
- Implementar inclusão, incremento, redução e remoção de itens.
- Implementar cálculos decimais.
- Implementar transações e preservação do preço histórico.
- Implementar encerramento e cancelamento.

### Etapa 3 — Consulta do cliente

- Criar geração segura de código de consulta.
- Criar geração/exibição de QR Code.
- Criar página pública responsiva.
- Criar endpoint público somente de leitura.
- Implementar atualização periódica.
- Implementar revogação e invalidação de acesso.

### Etapa 4 — Histórico e validação

- Implementar histórico de comandas.
- Registrar operações e responsáveis.
- Testar permissões e isolamento entre comandas.
- Testar preços alterados depois do lançamento.
- Testar concorrência de lançamentos e atualização dos totais.
- Testar uso em celular e diferentes tamanhos de tela.

## 10. Decisões ainda pendentes

Estas escolhas não foram confirmadas e devem ser resolvidas antes da implementação correspondente.

### 10.1. Identificação da comanda

Alternativas:

- **Individual por cliente:** cada cliente possui uma comanda.
- **Por mesa:** uma comanda é compartilhada por todos na mesa.
- **Ambos:** o funcionário escolhe entre comanda individual ou por mesa.

Recomendação preliminar: suportar ambos, se esse for realmente o fluxo operacional da cervejaria. Caso contrário, iniciar com o modelo mais utilizado para reduzir complexidade.

### 10.2. Pagamentos

Alternativas:

- Pagamento somente no encerramento.
- Pagamentos parciais durante o consumo.
- Pagamentos parciais e quitação final.

Recomendação preliminar: iniciar com encerramento e registro do pagamento final, deixando pagamentos parciais, divisão de conta e múltiplas formas de pagamento para uma etapa posterior. O módulo financeiro ainda precisa de especificação própria.

### 10.3. Cancelamento e remoção de itens

Definir quem pode remover itens, se é exigida justificativa e se o lançamento removido deve permanecer em histórico de auditoria. Recomenda-se não apagar silenciosamente operações já realizadas.

### 10.4. Código/QR Code

Definir se o código será válido somente enquanto a comanda estiver aberta ou se continuará permitindo consulta após o fechamento. Recomendação: invalidar o código público no encerramento, ou oferecer uma política explícita de consulta histórica com credencial diferente.

### 10.5. Mesas

Definir se haverá cadastro prévio de mesas e controle de ocupação ou se o campo será inicialmente uma identificação livre.

## 11. Funcionalidades para versões futuras

Não fazem parte do escopo inicial, mas podem ser adicionadas sobre a estrutura proposta:

- Controle de estoque.
- Cadastro de fornecedores e entrada de mercadorias.
- Registro de pagamentos por Pix, dinheiro e cartão.
- Pagamentos parciais e divisão da conta.
- Impressão de comprovantes.
- Descontos e promoções.
- Relatórios de produtos mais vendidos e faturamento.
- Gestão de mesas e ocupação.
- Controle de turnos e fechamento de caixa.
- Integração com impressora térmica.

## 12. Critérios de aceite

- [ ] Cadastrar produto com nome e preço.
- [ ] Permitir descrição e imagem opcionais.
- [ ] Editar, pesquisar, ativar e desativar produtos.
- [ ] Impedir lançamento de produto inativo.
- [ ] Abrir comanda e gerar número único.
- [ ] Associar funcionário responsável.
- [ ] Informar cliente e mesa opcionalmente.
- [ ] Adicionar produtos e incrementar quantidades.
- [ ] Reduzir quantidades e remover itens com controle adequado.
- [ ] Exibir preço unitário e subtotal de cada item.
- [ ] Calcular total da comanda corretamente.
- [ ] Preservar o preço histórico dos itens.
- [ ] Encerrar e cancelar comandas conforme permissões.
- [ ] Consultar histórico de comandas e seus itens.
- [ ] Gerar código de consulta seguro e QR Code.
- [ ] Permitir ao cliente consultar a comanda pelo código/QR Code.
- [ ] Atualizar a visualização do cliente após novos lançamentos.
- [ ] Impedir o cliente de realizar pedidos ou modificar a comanda.
- [ ] Impedir acesso do cliente a comandas de terceiros sem o respectivo código.
- [ ] Invalidar/revogar o acesso conforme a política definida.
- [ ] Validar as operações em transações e testar concorrência.

## 13. Observação final

O planejamento separa claramente catálogo de produtos, comandas, itens da comanda e consulta pública. A decisão técnica mais importante é preservar o preço unitário no momento do lançamento e tratar o código de consulta como uma credencial secreta. As decisões pendentes da seção 10 devem ser confirmadas antes de fechar o modelo definitivo e escrever o DDL.

**Nenhuma alteração no código ou no banco de dados foi realizada como parte deste planejamento.**
