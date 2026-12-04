BEGIN;
ALTER TABLE comanda ADD COLUMN nome_publico varchar(100);
ALTER TABLE comanda ADD CONSTRAINT nome_publico_preenchido CHECK (nome_publico IS NULL OR length(trim(nome_publico)) > 0);
CREATE UNIQUE INDEX comanda_nome_aberto ON comanda(lower(nome_publico)) WHERE situacao='Aberta';
CREATE TABLE credito_taxa (
 id_taxa bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 mensal numeric(8,4) NOT NULL CHECK (mensal>=0), inicio timestamptz NOT NULL DEFAULT now(),
 funcionario bigint NOT NULL REFERENCES usuario
);
CREATE TABLE credito_movimentacao (
 id_movimentacao bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tomador varchar(120) NOT NULL,
 descricao varchar(150) NOT NULL, valor numeric(12,2) NOT NULL CHECK(valor>0),
 natureza varchar(7) NOT NULL CHECK(natureza IN ('Receita','Despesa')), fixa boolean NOT NULL,
 data date NOT NULL, funcionario bigint NOT NULL REFERENCES usuario, operacao uuid NOT NULL UNIQUE
);
CREATE TABLE credito_contrato (
 id_contrato bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tomador varchar(120) NOT NULL,
 principal numeric(12,2) NOT NULL CHECK(principal>0), saldo_mensal numeric(12,2) NOT NULL,
 id_taxa bigint NOT NULL REFERENCES credito_taxa, funcionario bigint NOT NULL REFERENCES usuario,
 criado date NOT NULL DEFAULT CURRENT_DATE, operacao uuid NOT NULL UNIQUE
);
CREATE TABLE credito_parcela (
 id_contrato bigint NOT NULL REFERENCES credito_contrato, numero integer NOT NULL,
 vencimento date NOT NULL, valor numeric(14,2) NOT NULL CHECK(valor>0),
 pago_em timestamptz, recebido_por bigint REFERENCES usuario, PRIMARY KEY(id_contrato,numero)
);
COMMIT;
