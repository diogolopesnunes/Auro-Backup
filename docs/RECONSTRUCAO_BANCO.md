# Reconstrução do banco de dados — Auro

## Escopo e método

Esta reconstrução foi feita a partir do código-fonte de `RafaelMelin33/Auro`, principalmente `main.py` (100.747 caracteres, 2.4 mil linhas), comparado com a cópia presente neste repositório. O caminho configurado no código original é `C:\\Users\\Aluno\\Desktop\\AURO2.FDB`.

Foram inventariadas as funções Python e as instruções SQL executadas com `cursor.execute`. O código contém 130 ocorrências de `execute` (uma está comentada); as demais foram agrupadas por função e finalidade. Também foram conferidos os formulários HTML usados para cadastro e edição.

**Limite importante:** o arquivo físico `AURO2.FDB` e seu DDL não estão no repositório. Portanto, este documento distingue:
- **Confirmado pelo código:** tabelas, nomes de colunas, operações, relacionamentos usados e alguns domínios de valores.
- **Inferido/proposto:** tipos SQL, tamanhos, nulabilidade, chaves, defaults e índices. Esses itens precisam ser validados quando o banco puder ser testado com a aplicação.

O objetivo é preservar o comportamento observado, não redesenhar o produto.

## Resultado da análise

### Tabelas identificadas

Foram identificadas cinco tabelas ativas nas consultas SQL:

1. `USUARIO`
2. `TAXA`
3. `MOVIMENTACAO`
4. `EMPRESTIMO`
5. `EMPRESTIMO_PARCELA`

Não foi encontrada consulta ativa a outras tabelas. Há uma consulta antiga, totalmente comentada, que tentaria buscar parcelas de empréstimo diretamente de `EMPRESTIMO_PARCELA`.

### 1. USUARIO

**Colunas comprovadas por SQL:**

| Coluna | Evidência / uso |
|---|---|
| `ID_USUARIO` | Identificador usado em joins, sessões e referências |
| `NOME` | Cadastro, login, listagens e relatórios |
| `EMAIL` | Cadastro, verificação de duplicidade e edição |
| `SENHA` | Hash de senha de usuário; senha de administrador é comparada diretamente no código |
| `CPF` | Identificação e chave de busca; validação de CPF na aplicação |
| `SITUACAO` | 0 ativo; 1 inativo/bloqueado |
| `TIPO` | 0 usuário comum; 1 administrador |
| `TENTATIVA` | Contador de tentativas de login; bloqueio ao atingir 3 |
| `DATA_NASCIMENTO` | Cadastro, edição e exibição de perfil |

**Restrições propostas:** PK em `ID_USUARIO`; unicidade em `CPF` e `EMAIL`. O formulário exige os campos pessoais, CPF e e-mail. O cadastro comum grava `SITUACAO=0`, `TIPO=0`, `TENTATIVA=0`; o cadastro administrativo grava `TIPO=1` e data de nascimento fixa `2000-01-01`.

### 2. TAXA

| Coluna | Evidência / uso |
|---|---|
| `ID_TAXA` | PK referenciada por empréstimos |
| `DESCRICAO` | Cadastro e edição de taxa |
| `VALOR` | Valor usado na simulação e cálculo do empréstimo |
| `DATA_INICIO` | Ordenação e início da vigência |
| `DATA_FINAL` | `NULL` indica a taxa vigente; ao cadastrar uma nova, a anterior recebe `CURRENT_DATE` |

**Relacionamento proposto:** uma taxa pode estar associada a vários empréstimos. A aplicação procura a taxa vigente com `DATA_FINAL IS NULL`.

### 3. MOVIMENTACAO

| Coluna | Evidência / uso |
|---|---|
| `ID_MOVIMENTACAO` | PK usada para edição e exclusão |
| `DESCRICAO` | Extrato, histórico e relatórios; aplicação limita a 250 caracteres |
| `VALOR` | Somatórios, receitas, despesas e parcelas |
| `DATA_ATUAL` | Filtros por mês/ano e ordenação |
| `CONDICAO` | 0 = despesa; 1 = receita |
| `TIPO` | 0 = fixa; 1 = variável; 2 = parcela/lançamento de empréstimo |
| `ID_USUARIO` | Dono da movimentação |

A aplicação insere movimentações manuais sem informar `DATA_ATUAL`, então a proposta usa `DEFAULT CURRENT_DATE`. Isso é uma inferência necessária para compatibilizar os INSERTs com as consultas por data; precisa ser validada.

**Relacionamento:** `MOVIMENTACAO.ID_USUARIO` → `USUARIO.ID_USUARIO`.

### 4. EMPRESTIMO

| Coluna | Evidência / uso |
|---|---|
| `ID_EMPRESTIMO` | PK e referência em parcelas |
| `VALOR_TOTAL` | Total do empréstimo |
| `QTD_PARCELA` | Quantidade de parcelas |
| `SITUACAO` | Gravada como 0 na criação; significado dos demais valores não está definido no código |
| `DATA_EMPRESTIMO` | Data do empréstimo |
| `ID_USUARIO` | Usuário que recebe o empréstimo |
| `ID_TAXA` | Taxa aplicada |
| `VALOR_ORIGINAL` | Valor solicitado originalmente |

**Relacionamentos:** empréstimo pertence a um usuário e referencia uma taxa.

### 5. EMPRESTIMO_PARCELA

| Coluna | Evidência / uso |
|---|---|
| `ID_EMPRESTIMO` | Empréstimo ao qual a parcela pertence |
| `VALOR_PARCELA` | Valor calculado da parcela |
| `DATA_VENCIMENTO` | Data gravada para vencimento |
| `SEQUENCIA_PARCELA` | Número sequencial da parcela |

O código insere as parcelas com essas quatro colunas. Não há consulta ativa à tabela. A chave composta proposta é (`ID_EMPRESTIMO`, `SEQUENCIA_PARCELA`), mas a existência de uma PK artificial no banco original não pode ser descartada.

## Relacionamentos propostos

```text
USUARIO 1 ───── N MOVIMENTACAO
USUARIO 1 ───── N EMPRESTIMO
TAXA    1 ───── N EMPRESTIMO
EMPRESTIMO 1 ─ N EMPRESTIMO_PARCELA
```

A relação entre parcelas e movimentações **não é implementada por FK no código**: ao confirmar empréstimo, o sistema grava o valor recebido e cada parcela também em `MOVIMENTACAO`, além de gravar a parcela em `EMPRESTIMO_PARCELA`. O identificador da movimentação não é guardado na tabela de parcelas.

## Domínios observados

| Campo | Valores usados |
|---|---|
| `USUARIO.TIPO` | 0 usuário; 1 administrador |
| `USUARIO.SITUACAO` | 0 ativo; 1 inativo/bloqueado |
| `MOVIMENTACAO.CONDICAO` | 0 despesa; 1 receita |
| `MOVIMENTACAO.TIPO` | 0 fixa; 1 variável; 2 empréstimo/parcela |
| `EMPRESTIMO.SITUACAO` | 0 na criação; demais estados desconhecidos |
| `TAXA.DATA_FINAL` | NULL = vigente |

## Inventário das funções que acessam o banco

As funções abaixo executam SQL diretamente ou chamam a rotina de histórico que executa SQL:

| Função | Tabelas | Operações / finalidade |
|---|---|---|
| `atualizaHistorico` | MOVIMENTACAO; (EMPRESTIMO_PARCELA em SQL comentado) | Busca movimentações fixas, variáveis e parcelas; agrega receitas e despesas por mês |
| `cadastro` | USUARIO | Verifica CPF/e-mail, insere usuário e recupera ID |
| `login` | USUARIO | Busca credenciais, valida situação/tipo e atualiza tentativas |
| `perfil_admin` | USUARIO, TAXA | Lista usuários e administradores; lista taxas |
| `perfil_cliente` | USUARIO, MOVIMENTACAO | Busca nascimento e totais de receitas/despesas |
| `editar_usuario` | USUARIO | Verifica duplicidades, lê e atualiza dados pessoais, senha e situação |
| `visualizar_usuario` | USUARIO | Consulta dados do usuário por CPF |
| `cadastrar_adm` | USUARIO | Verifica duplicidades e cadastra administrador |
| `dashboard` | MOVIMENTACAO | Calcula totais, quantidade de lançamentos e indicadores por mês/ano |
| `dashboard_simulacao_analise` | TAXA, MOVIMENTACAO | Obtém taxa vigente e calcula comprometimento/risco com receitas e despesas |
| `confirmar_emprestimo` | TAXA, EMPRESTIMO, MOVIMENTACAO, EMPRESTIMO_PARCELA | Grava empréstimo, crédito recebido, parcelas e movimentações correspondentes |
| `dashboard_extrato` | MOVIMENTACAO | Lista receitas/despesas e soma valores |
| `admin_dashboard` | USUARIO, MOVIMENTACAO | Localiza usuário e monta indicadores para o administrador |
| `admin_dashboard_extrato` | USUARIO, MOVIMENTACAO | Extrato de outro usuário |
| `admin_dashboard_historico` | USUARIO; MOVIMENTACAO via `atualizaHistorico` | Histórico mensal de outro usuário |
| `admin_dashboard_simulacao` | USUARIO | Localiza usuário para simulação administrativa |
| `admin_dashboard_simulacao_analise` | USUARIO, TAXA, MOVIMENTACAO | Analisa comprometimento/risco de outro usuário |
| `admin_confirmar_emprestimo` | USUARIO, TAXA, EMPRESTIMO, MOVIMENTACAO, EMPRESTIMO_PARCELA | Registra empréstimo em nome de usuário |
| `admin_cadastrar_receita` | USUARIO, MOVIMENTACAO | Localiza usuário e cadastra receita |
| `admin_cadastrar_despesa` | USUARIO, MOVIMENTACAO | Localiza usuário e cadastra despesa |
| `admin_editar_receita` | USUARIO, MOVIMENTACAO | Localiza usuário, consulta e atualiza receita |
| `admin_editar_despesa` | USUARIO, MOVIMENTACAO | Localiza usuário, consulta e atualiza despesa |
| `admin_deletar_receita` | USUARIO, MOVIMENTACAO | Localiza usuário e exclui receita |
| `admin_deletar_despesa` | USUARIO, MOVIMENTACAO | Localiza usuário e exclui despesa |
| `cadastrar_despesa` | MOVIMENTACAO | Insere despesa |
| `cadastrar_receita` | MOVIMENTACAO | Insere receita |
| `cadastrar_taxa` | TAXA | Verifica taxa do dia, encerra taxa vigente e insere nova |
| `editar_receita` | MOVIMENTACAO | Consulta e atualiza receita própria |
| `editar_despesa` | MOVIMENTACAO | Consulta e atualiza despesa própria |
| `deletar_receita` | MOVIMENTACAO | Confere propriedade e exclui receita |
| `deletar_despesa` | MOVIMENTACAO | Confere propriedade e exclui despesa |
| `editar_taxa` | TAXA | Consulta e atualiza taxa |
| `deletar_taxa` | TAXA | Consulta e exclui taxa |
| `gerar_relatorio_usuario` | USUARIO, MOVIMENTACAO | Localiza usuário e lê movimentações para PDF |
| `gerar_relatorio_emprestimos` | USUARIO, EMPRESTIMO | Relatório de empréstimos por usuário |

As funções de página pública, autenticação de tela, logout e validação de CPF não executam SQL diretamente. As rotas administrativas espelham boa parte das operações do usuário, aplicadas ao CPF selecionado.

## Decisões de modelagem e pontos que precisam ser confirmados

1. **Tipos numéricos:** foi proposto `NUMERIC(18,2)` para valores monetários. A escala original não é conhecida; a taxa pode precisar de mais casas decimais.
2. **Chaves identity:** o SQL proposto usa identity do Firebird 3+. O DDL original não está disponível para confirmar generators/triggers ou identity.
3. **Tamanho de textos:** nomes, e-mail e descrições receberam limites conservadores com base nos formulários e validações; precisam ser comparados com os limites originais.
4. **Data da movimentação:** INSERTs manuais omitem `DATA_ATUAL`; o default `CURRENT_DATE` é uma inferência.
5. **Parcelas:** a aplicação grava `DATA_VENCIMENTO` com a mesma variável `data_empr` em cada parcela. Não foi corrigido para não alterar o comportamento original, mas deve ser revisado.
6. **Taxa:** o significado/unidade de `TAXA.VALOR` (percentual mensal, anual ou outro formato) não está formalizado em constraints.
7. **Situação do empréstimo:** somente o valor inicial 0 aparece. Não inventar os demais estados.
8. **Integridade referencial:** as FKs propostas refletem os joins e IDs usados, mas a exclusão de usuário/taxa pode exigir política `RESTRICT`; não aplicar cascata sem verificar o comportamento desejado.
9. **Senha administrativa:** o código compara a senha administrativa em texto puro, ao contrário dos usuários comuns. Isso é um problema de segurança da aplicação, não uma razão para armazenar senha em texto puro no novo banco. Antes da migração, definir um processo de hash para administradores.
10. **Consultas:** a função `atualizaHistorico` filtra movimentações fixas por mês e ano e variáveis por mês sem ano em alguns trechos. O schema não corrige essa lógica; é comportamento da aplicação a revisar separadamente.

## Próxima etapa

Antes de executar o DDL:
1. revisar os tipos e tamanhos propostos;
2. decidir se o alvo continua Firebird ou se será PostgreSQL;
3. validar as regras de exclusão e os estados de empréstimo;
4. então criar o banco vazio, executar o script e testar todas as rotas/consultas.

O arquivo `database/schema_proposto.sql` é um ponto de partida para Firebird 3+, não uma cópia comprovada do DDL perdido.
