BEGIN;
ALTER TABLE produto ADD COLUMN sku varchar(64) UNIQUE,
 ADD COLUMN modelo varchar(120) NOT NULL DEFAULT '', ADD COLUMN variacao varchar(80) NOT NULL DEFAULT '',
 ADD COLUMN custo numeric(12,2) CHECK(custo>=0), ADD COLUMN minimo integer NOT NULL DEFAULT 0 CHECK(minimo>=0);
CREATE TABLE codigo_produto (
 codigo varchar(80) PRIMARY KEY CHECK(trim(codigo)<>''), id_produto bigint NOT NULL REFERENCES produto,
 unidades integer NOT NULL DEFAULT 1 CHECK(unidades BETWEEN 1 AND 9999), principal boolean NOT NULL DEFAULT false
);
INSERT INTO codigo_produto(codigo,id_produto,principal) SELECT codigo_barras,id_produto,true FROM produto WHERE codigo_barras IS NOT NULL;
CREATE FUNCTION sincronizar_codigo_produto() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='UPDATE' AND OLD.codigo_barras IS NOT DISTINCT FROM NEW.codigo_barras THEN RETURN NEW; END IF;
 DELETE FROM codigo_produto WHERE id_produto=NEW.id_produto AND principal;
 IF NEW.codigo_barras IS NOT NULL THEN
   INSERT INTO codigo_produto(codigo,id_produto,principal) VALUES(NEW.codigo_barras,NEW.id_produto,true);
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER codigo_principal AFTER INSERT OR UPDATE OF codigo_barras ON produto FOR EACH ROW EXECUTE FUNCTION sincronizar_codigo_produto();
CREATE TABLE movimento_estoque (
 id_movimento bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, id_produto bigint NOT NULL REFERENCES produto,
 quantidade integer NOT NULL, motivo text NOT NULL, data timestamptz NOT NULL DEFAULT now(),
 operador bigint NOT NULL REFERENCES usuario, id_comanda bigint REFERENCES comanda
);
CREATE INDEX estoque_produto ON movimento_estoque(id_produto);
CREATE VIEW estoque_produto_atual AS SELECT p.id_produto,coalesce(sum(m.quantidade),0) AS saldo FROM produto p
 LEFT JOIN movimento_estoque m USING(id_produto) GROUP BY p.id_produto;
ALTER TABLE comanda_item ALTER COLUMN nome TYPE varchar(220);
ALTER TABLE comanda_item ADD COLUMN custo_venda numeric(12,2);
CREATE FUNCTION baixar_estoque_venda() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 PERFORM p.id_produto FROM produto p JOIN comanda_item i USING(id_produto)
 WHERE i.id_comanda=NEW.id_comanda ORDER BY p.id_produto FOR UPDATE OF p;
 UPDATE comanda_item i SET custo_venda=p.custo FROM produto p WHERE p.id_produto=i.id_produto AND i.id_comanda=NEW.id_comanda;
 INSERT INTO movimento_estoque(id_produto,quantidade,motivo,operador,id_comanda)
 SELECT id_produto,-quantidade,'Venda',NEW.id_funcionario,NEW.id_comanda FROM comanda_item WHERE id_comanda=NEW.id_comanda;
 RETURN NEW;
END $$;
CREATE TRIGGER estoque_venda AFTER UPDATE OF situacao ON comanda FOR EACH ROW
 WHEN(OLD.situacao='Aberta' AND NEW.situacao='Fechada') EXECUTE FUNCTION baixar_estoque_venda();
CREATE TABLE fornecedor(id_fornecedor bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,nome varchar(120) NOT NULL UNIQUE);
CREATE TABLE pedido_compra(id_pedido bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,id_fornecedor bigint NOT NULL REFERENCES fornecedor,
 id_produto bigint NOT NULL REFERENCES produto, pedido integer NOT NULL CHECK(pedido>0), recebido integer NOT NULL DEFAULT 0 CHECK(recebido BETWEEN 0 AND pedido),
 custo numeric(12,2) NOT NULL CHECK(custo>=0));
CREATE TABLE devolucao(id_devolucao bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,id_comanda_item bigint NOT NULL REFERENCES comanda_item,
 quantidade integer NOT NULL CHECK(quantidade>0), revendivel boolean NOT NULL, motivo text NOT NULL,
 data timestamptz NOT NULL DEFAULT now(), id_troca bigint REFERENCES comanda);
CREATE TABLE titulo_loja(id_titulo bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,descricao text NOT NULL,
 vencimento date NOT NULL,valor numeric(18,2) NOT NULL CHECK(valor<>0), baixa date, conta text NOT NULL,
 id_pagamento bigint UNIQUE REFERENCES pagamento, taxa numeric(18,2) NOT NULL DEFAULT 0 CHECK(taxa>=0));
CREATE TABLE operacao_loja(operacao uuid PRIMARY KEY, operador bigint NOT NULL REFERENCES usuario, destino text);
CREATE FUNCTION prever_cartao() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_TABLE_NAME='pagamento' THEN
   IF NEW.forma='Cartão' THEN
     INSERT INTO titulo_loja(descricao,vencimento,valor,conta,id_pagamento)
     VALUES('Cartão · venda #'||NEW.id_comanda,(NEW.recebido_em AT TIME ZONE 'America/Sao_Paulo')::date+30,NEW.valor,'Banco',NEW.id_pagamento);
   END IF;
 ELSE
   IF NEW.anterior='Cartão' OR NEW.nova='Cartão' THEN
     INSERT INTO titulo_loja(descricao,vencimento,valor,conta)
     VALUES('Ajuste cartão · pagamento #'||NEW.id_pagamento,(NEW.data AT TIME ZONE 'America/Sao_Paulo')::date,
       CASE WHEN NEW.anterior='Cartão' THEN -NEW.valor ELSE NEW.valor END,'Banco');
   END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER prever_pagamento AFTER INSERT ON pagamento FOR EACH ROW EXECUTE FUNCTION prever_cartao();
CREATE TRIGGER prever_ajuste AFTER INSERT ON ajuste_pagamento FOR EACH ROW EXECUTE FUNCTION prever_cartao();
CREATE TABLE inicio_varejo(inicio timestamptz NOT NULL);
INSERT INTO inicio_varejo VALUES(now());
CREATE VIEW fluxo_loja AS
 SELECT (recebido_em AT TIME ZONE 'America/Sao_Paulo')::date AS dia, 'Venda #'||id_comanda AS descricao,
 CASE WHEN forma='Dinheiro' THEN 'Gaveta' ELSE 'Banco' END AS conta, valor, true AS realizado FROM lancamento_caixa
 WHERE forma<>'Cartão' OR recebido_em<(SELECT inicio FROM inicio_varejo)
 UNION ALL SELECT data,descricao,'Banco',-valor,true FROM despesa
 UNION ALL SELECT (data AT TIME ZONE 'America/Sao_Paulo')::date,motivo,'Gaveta',valor,true FROM movimento_gaveta
 UNION ALL SELECT coalesce(baixa,vencimento),descricao,conta,valor-taxa,baixa IS NOT NULL FROM titulo_loja
 WHERE baixa IS NULL OR conta<>'Gaveta';
COMMIT;
