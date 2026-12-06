# Erisia · Gestão de lojas

PDV, comandas, estoque, compras, trocas, financeiro e relatórios para a equipe.

## Instalar no computador do caixa (Windows)

1. Instale Python 3.12 com o launcher `py` e o servidor PostgreSQL local. Durante a instalação do PostgreSQL, anote a senha do usuário postgres e deixe o serviço configurado para iniciar com o Windows.
2. Extraia o projeto em uma pasta permanente. Com internet na primeira instalação, execute **Instalar-Caixa.cmd**. Informe a porta e a senha do PostgreSQL. O instalador cria um banco vazio exclusivo, gera a chave de sessão e solicita os dados do primeiro funcionário. Para retomar apenas o cadastro, execute `.venv\Scripts\python local\iniciar.py funcionario`.
3. Execute **Abrir-Caixa.cmd** e mantenha a janela aberta durante o expediente. O navegador abre em `http://127.0.0.1:8765/equipe/balcao`. Pode criar um atalho para esse arquivo na área de trabalho. Depois da instalação, o caixa precisa apenas do computador e do serviço PostgreSQL local. O React compilado e as etiquetas estão no próprio projeto.
4. No primeiro uso, confira o estoque físico em **Produtos e estoque → Inventário por leitura**. Produtos antigos começam sem saldo inicial e vendas anteriores à migração não são baixadas retroativamente. Produtos vendidos sem saldo ficam negativos para conferência.
5. Configure o leitor físico em modo teclado com terminador Enter ou Tab. No PDV, posicione o cursor no campo de leitura. Um código de caixa com fator 12 adiciona 12 unidades pelo preço unitário cadastrado.
6. Recebíveis de cartão começam com vencimento estimado de 30 dias. Em **Financeiro**, ajuste a data e a taxa ao contrato da maquininha e confirme o recebimento quando cair na conta. A entrada por compra atualiza o custo unitário pela última compra. A margem das vendas antigas sem custo fica identificada como parcial.
7. Faça backup periódico do banco exibido pelo instalador usando o Backup do pgAdmin (formato Custom) para outra mídia e teste a restauração em banco separado. Proteja também a configuração no perfil Windows em `%LOCALAPPDATA%\ErisiaCaixa\config.json`. Ela contém credenciais. Para migrar dados já existentes no Neon, restaure o backup em um banco local separado, aplique apenas as migrações pendentes e aponte DATABASE_URL da configuração para ele antes de iniciar vendas.

O programa registra Pix e cartão informados pela equipe. A autorização da maquininha, a confirmação bancária de Pix e a emissão fiscal são operações externas. O banco local funciona de maneira independente do Neon. Para evitar dois históricos divergentes, escolha um banco operacional por loja.

Identidade visual por instalação em [Configurar uma loja](docs/LOJAS.md).

## Preparação

1. Crie um ambiente virtual com Python 3.10 ou superior e execute `pip install -r requirements.txt`.
2. Configure `DATABASE_URL` com a conexão PostgreSQL e `SECRET_KEY` com um segredo aleatório estável da instalação. Você pode gerar um com `python -c "import secrets; print(secrets.token_hex(32))"`.
3. Para um banco PostgreSQL vazio, execute **uma vez** [`database/definitivo.sql`](database/definitivo.sql) pelo editor SQL ou pelo psql. Ele inclui o esquema inicial e todas as migrações em uma transação. Para um banco existente, aplique somente as migrações pendentes de `database/migrations/`, na ordem numérica.
4. Em uma instalação nova, execute `flask --app main criar-funcionario --administrador` para criar o primeiro administrador. Para os atendentes, use `flask --app main criar-funcionario`. O comando pede a senha sem exibi-la. Administradores ativos já existentes podem entrar com o CPF cadastrado. Para autorizar uma conta comum existente, atribua `atendimento=true` ao respectivo registro em `usuario`.
5. Inicie com `flask --app main run`. Em produção, use HTTPS e o ponto de entrada WSGI `main:app`.

## Frontend React

O código das telas fica em `frontend/src`. Para recompilar, entre em `frontend`, execute `npm ci` e `npm run build` com Node 22.12 ou superior. O Vite gera `static/loja/app.js`, versionado junto com os fontes para manter o deploy Flask da Vercel. O Flask entrega as páginas React e processa formulários e consultas JSON na mesma origem.

## Atualizações do banco

Adicione cada mudança de esquema em um novo arquivo SQL numerado em `database/migrations/`, com `BEGIN;` na primeira linha e `COMMIT;` na última. Em seguida, rode `python database/gerar_sql_definitivo.py` na raiz do projeto e inclua a migração e o `database/definitivo.sql` no mesmo commit. O gerador usa `database/base.sql` como base e aplica as migrações em ordem.
