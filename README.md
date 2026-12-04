# Cervejaria Auro

Sistema React, Flask e PostgreSQL para atendimento por comandas. O cliente acessa a página inicial pelo celular, pelo nome exato da comanda, código ou QR Code. A equipe entra diretamente em `/equipe`.

## Preparação

1. Crie um ambiente virtual com Python 3.10 ou superior e execute `pip install -r requirements.txt`.
2. Configure `DATABASE_URL` com a conexão PostgreSQL e `SECRET_KEY` com um segredo aleatório estável da instalação. Você pode gerar um com `python -c "import secrets; print(secrets.token_hex(32))"`.
3. Execute **uma vez** o arquivo `database/cervejaria.sql` no banco de destino pelo editor SQL ou pelo psql. A migração é transacional, aceita uma base vazia ou a tabela PostgreSQL de usuários compatível do Auro e preserva os registros existentes.
   Em seguida, aplique uma vez `database/migrations/002_nome_e_credito.sql`. Em um banco que já usa comandas, execute somente essa segunda migração.
4. Em uma instalação nova, execute `flask --app main criar-funcionario --admin` para criar o primeiro administrador. Para os atendentes, use `flask --app main criar-funcionario`. O comando pede a senha sem exibi-la. Administradores ativos já existentes podem entrar com o CPF do Auro. Para autorizar uma conta comum existente, atribua `atendimento=true` ao respectivo registro em `usuario`.
5. Inicie com `flask --app main run`. Em produção, use HTTPS e o ponto de entrada WSGI `main:app`. Abra o painel da equipe pelo endereço público da instalação para que os QR Codes apontem para o endereço que os celulares conseguem acessar.

## Atendimento

O administrador cadastra os produtos em **Produtos**. Em **Comandas**, a equipe abre um atendimento, combina o nome de consulta com o cliente e lança o consumo. O histórico registra os responsáveis por cada movimento. O guia de regras, cálculos e decisões está em [Planejamento da atualização](docs/PLANEJAMENTO_ATUALIZACAO_CERVEJARIA.md).

## Frontend React

O código das telas fica em `frontend/src`. Para recompilar, entre em `frontend`, execute `npm ci` e `npm run build` com Node 22.12 ou superior. O Vite gera `static/cervejaria/app.js`, versionado junto com os fontes para manter o deploy Flask da Vercel. O Flask entrega as páginas React e processa formulários e consultas JSON na mesma origem.

## Preparação para abrir a cervejaria

1. No Neon, faça um backup ou crie uma branch do banco antes da migração. Aplique a migração 002 no Preview. Comandas já abertas continuam acessíveis pelo código anterior. Em **Mais opções → Nome para consulta pública**, a equipe pode habilitar o acesso pelo nome em uma comanda antiga.
2. Teste no celular: abra **Mesa 08 João**, lance dois produtos, abra a página inicial em outro navegador, consulte pelo nome e confira as quantidades e o fechamento. Cada comanda aberta precisa de um nome único, comparado sem distinguir maiúsculas. Quem souber o nome poderá consultar o consumo. Use apelidos ou identificadores combinados no balcão.
3. Como administrador, abra **Crédito**, defina a taxa mensal e registre receitas/despesas ou informe o saldo disponível na simulação. Use uma identificação distinta por tomador. Simule, confirme o contrato e confira o recebimento de uma parcela. As taxas ficam vinculadas aos contratos. O novo módulo usa tabelas próprias no PostgreSQL. Contratos antigos do Firebird exigem importação específica.
4. No projeto Vercel **auro-backup**, configure um banco de produção, aplique nele as migrações na ordem indicada acima e configure `DATABASE_URL` e uma `SECRET_KEY` exclusiva no ambiente **Production**. Crie o administrador e os funcionários reais. Confira que as contas de exemplo não têm acesso ao ambiente real.
5. Quando os testes estiverem aceitos, publique a revisão aprovada na branch de produção configurada na Vercel. Abra o domínio definitivo em uma aba anônima de celular para verificar acesso público sem login da Vercel. Teste também o login interno, o QR emitido nesse domínio e a primeira comanda de ponta a ponta antes de iniciar o atendimento.
