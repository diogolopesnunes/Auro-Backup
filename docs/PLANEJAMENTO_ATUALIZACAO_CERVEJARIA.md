# Atualização do Auro para atendimento de cervejaria

## Áreas e permissões

| Área | Entrada | Operações |
|---|---|---|
| Cliente | Página inicial ou QR Code | Consultar a comanda pelo nome exato, código ou QR, sem cadastro |
| Funcionário | Acesso direto em `/equipe` | Abrir, lançar, reduzir e remover itens, fechar, cancelar, reemitir acesso e consultar histórico |
| Administrador | Mesmo painel da equipe | Operações de atendimento e manutenção do catálogo |

O layout público tem cabeçalho próprio, sem navegação de equipe. A página inicial continua pública mesmo quando o navegador possui uma sessão de funcionário. O backend autentica o operador e consulta a permissão e a situação da conta a cada requisição interna. Contas comuns preexistentes dependem de autorização explícita para atender. A aplicação financeira anterior está arquivada em `auro_legado.py`; suas rotas de cadastro e perfil ficam fora do aplicativo publicado.

## Produtos e comandas

Nome e preço são obrigatórios. O preço aceita zero e até duas casas decimais. Descrição e foto são opcionais. A busca inclui produtos desativados para administradores. A desativação preserva os lançamentos e impede novas inclusões. Na Vercel, o disco da instância não é um armazenamento compartilhado durável. A imagem validada é redimensionada, convertida em JPEG e persistida no PostgreSQL junto ao produto.

O número da comanda é o próprio identificador, exibido com pelo menos quatro dígitos. O nome da comanda é obrigatório e único entre as abertas. A mesa é opcional. Uma mesa pode ter várias comandas individuais. O painel mostra o número de comandas abertas e o total em consumo. Cada cartão informa quantidade de unidades, total, abertura e responsável.

Cada seleção de produto acrescenta uma unidade ao preço vigente. A linha guarda nome e preço no primeiro lançamento. Uma mudança de preço abre outra linha quando o produto volta a ser lançado. A redução remove uma unidade, e a remoção integral exige motivo. O total vem da soma dos subtotais em NUMERIC, dentro da mesma transação que lê ou altera a comanda. Alterações concorrentes são serializadas por comanda e o identificador de operação impede que o reenvio de um formulário duplique o lançamento.

| Produto | Quantidade | Unitário | Subtotal |
|---|---:|---:|---:|
| Heineken 600 ml | 3 | R$ 18,90 | R$ 56,70 |
| Original 600 ml | 2 | R$ 14,50 | R$ 29,00 |
| Coca-Cola 350 ml | 1 | R$ 6,00 | R$ 6,00 |
| **Total** | **6** | | **R$ 91,70** |

Mais uma Heineken a R$ 18,90 eleva o total para R$ 110,60. Se o preço passar então a R$ 20,00, a próxima garrafa fica em uma nova linha e a conta passa a R$ 130,60.

## Encerramento e auditoria

O funcionário confirma o recebimento integral para fechar. O sistema grava o valor pago e o horário. O cancelamento exige justificativa e conserva a composição da comanda no histórico. Fechamento e cancelamento bloqueiam alterações posteriores. A auditoria registra funcionário, ação e horário na mesma transação. O histórico é interno. Pagamento parcial, integração com adquirente, divisão, estoque, impressão e controle de ocupação ficam para versões futuras.

## Consulta pública

O funcionário entrega um código aleatório de 80 bits ou mostra o QR Code gerado localmente. O banco guarda o hash. O QR contém a URL pública com o código no fragmento. O navegador retira o fragmento da barra e envia o código no corpo da consulta. Cada leitura valida o código. A resposta contém identificação da comanda, mesa/cliente opcionais, horários, produtos, quantidades, valores e situação.

A página atualiza a cada cinco segundos enquanto visível. Ao receber o estado final, interrompe as consultas. Para que o cliente veja o encerramento, o código permanece válido por cinco minutos após fechar ou cancelar. Uma reemissão durante o atendimento invalida imediatamente o anterior. Consultas inválidas repetidas sofrem limite compartilhado por endereço de origem. O cliente também pode digitar o código e consultar pelo formulário sem JavaScript.

## Estrutura e operação

A branch usa psycopg2 e DATABASE_URL. O script executável desta atualização é `database/cervejaria.sql` para PostgreSQL. O esquema Firebird em `database/schema_proposto.sql` permanece como referência da reconstrução antiga.

| Tabela | Responsabilidade |
|---|---|
| usuario | Identidade da equipe e permissão explícita de atendimento |
| produto | Catálogo, situação e imagem |
| comanda | Cliente/mesa, abertura, encerramento, código e pagamento final |
| comanda_item | Quantidade, nome e preço históricos por produto e faixa de preço |
| comanda_evento | Histórico de operações e controle de repetição |
| tentativa_acesso | Contagem temporária de tentativas de acesso |

A interface mantém o logotipo Auro, a paleta verde e os cartões arredondados. O catálogo e o detalhe usam colunas no desktop e uma coluna no celular. O acesso da equipe e a preparação do banco estão documentados no README.

## Fluxo de balcão atualizado

A abertura leva diretamente ao consumo. A busca de comandas aceita mesa, cliente ou número. O catálogo permite vários lançamentos seguidos, e os controles de cada linha atualizam a quantidade e o total após a confirmação do servidor. No celular, o rodapé mantém o total e o botão de adicionar produto à mão. O funcionário confirma o preço atual ao acrescentar uma unidade a uma linha de preço antigo. No fechamento, o servidor verifica se o total exibido ainda corresponde ao consumo.

A equipe pode reapresentar o QR das novas comandas. O código é derivado por HMAC da chave da aplicação e do UUID do evento de abertura ou reemissão. A consulta pública continua validando o hash no banco. Códigos emitidos pela versão anterior, ou antes de trocar a SECRET_KEY, continuam funcionando até expirar ou serem substituídos. Para mostrar um novo QR nesses casos, a equipe confirma a substituição em Mais opções.

A consulta por nome está disponível para novas comandas e para antigas com nome público definido pela equipe. O gerenciamento de crédito administrativo e a preparação de produção estão descritos no README.
