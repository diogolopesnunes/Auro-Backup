# Cervejaria Auro

Sistema Flask e PostgreSQL para atendimento por comandas. O cliente acessa a página inicial pelo celular, com código ou QR Code. A equipe entra diretamente em `/equipe`.

## Preparação

1. Crie um ambiente virtual com Python 3.10 ou superior e execute `pip install -r requirements.txt`.
2. Configure `DATABASE_URL` com a conexão PostgreSQL e `SECRET_KEY` com um segredo aleatório estável da instalação. Você pode gerar um com `python -c "import secrets; print(secrets.token_hex(32))"`.
3. Execute **uma vez** o arquivo `database/cervejaria.sql` no banco de destino pelo editor SQL ou pelo psql. A migração é transacional, aceita uma base vazia ou a tabela PostgreSQL de usuários compatível do Auro e preserva os registros existentes.
4. Em uma instalação nova, execute `flask --app main criar-funcionario --admin` para criar o primeiro administrador. Para os atendentes, use `flask --app main criar-funcionario`. O comando pede a senha sem exibi-la. Administradores ativos já existentes podem entrar com o CPF do Auro. Para autorizar uma conta comum existente, atribua `atendimento=true` ao respectivo registro em `usuario`.
5. Inicie com `flask --app main run`. Em produção, use HTTPS e o ponto de entrada WSGI `main:app`. Abra o painel da equipe pelo endereço público da instalação para que os QR Codes apontem para o endereço que os celulares conseguem acessar.

## Atendimento

O administrador cadastra os produtos em **Produtos**. Em **Comandas**, a equipe abre um atendimento, entrega o código ao cliente e lança o consumo. O histórico registra os responsáveis por cada movimento. O guia de regras, cálculos e decisões está em [Planejamento da atualização](docs/PLANEJAMENTO_ATUALIZACAO_CERVEJARIA.md).
