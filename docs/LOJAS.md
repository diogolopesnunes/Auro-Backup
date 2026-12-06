# Configurar uma loja

Cada loja usa um projeto Vercel com domínio, banco PostgreSQL e chave de sessão próprios. Os projetos podem acompanhar a mesma branch e receber as mesmas versões. O servidor escolhe o banco pela variável DATABASE_URL do projeto.

1. Para cada loja nova, crie um banco PostgreSQL vazio e uma credencial exclusiva com acesso a esse banco. Execute database/definitivo.sql nele. Para uma instalação existente, continue aplicando somente as migrações pendentes.
2. Importe o mesmo repositório em outro projeto da Vercel, configure a branch de produção desejada e atribua um domínio próprio ao projeto.
3. Nas variáveis de ambiente desse projeto, defina DATABASE_URL e uma SECRET_KEY exclusiva. Configure um banco de testes separado para Preview.
4. Configure a identidade abaixo e faça um novo deploy. Use imagens públicas com URL HTTPS direta. Escolha uma cor primária escura o suficiente para o texto branco dos botões.
5. Com o ambiente local apontando para o novo banco, execute `flask --app main criar-funcionario` para cadastrar o responsável pela loja. Acesse /equipe/login no domínio dela. Produtos, comandas, funcionários e caixa pertencem ao respectivo banco.

| Variável opcional | Uso |
|---|---|
| LOJA_NOME | Nome no cabeçalho e na aba do navegador |
| LOJA_LOGO_URL | Imagem do cabeçalho |
| LOJA_ICONE_URL | Ícone da aba. Usa a logo personalizada quando omitido |
| LOJA_COR_PRIMARIA | Botões, links e destaques, por exemplo #71411F |
| LOJA_COR_TEXTO | Texto principal e segunda cor do degradê, por exemplo #34271F |
| LOJA_COR_FUNDO | Fundo das páginas, por exemplo #FAF5EB |

Os códigos de cor usam seis dígitos hexadecimais precedidos por #. Sem personalização, a instalação usa a identidade Erisia.

Na Vercel, defina as variáveis de identidade no ambiente do projeto e faça um novo deploy. No caixa local, adicione as mesmas chaves como campos de texto no arquivo `%LOCALAPPDATA%\ErisiaCaixa\config.json` e reinicie o caixa. Instalações anteriores continuam lendo o arquivo de configuração já existente. Para usar uma logo personalizada sem internet, coloque a imagem em `static/loja/` e defina `LOJA_LOGO_URL` como `/recursos/nome-do-arquivo.png`.
