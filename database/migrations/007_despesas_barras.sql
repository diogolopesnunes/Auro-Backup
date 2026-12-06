BEGIN;
ALTER TABLE produto ADD COLUMN codigo_barras varchar(14) UNIQUE CHECK (codigo_barras ~ '^([0-9]{8}|[0-9]{12,14})$');
CREATE TABLE despesa (
 id_despesa bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 data date NOT NULL, descricao varchar(150) NOT NULL, categoria varchar(40) NOT NULL,
 valor numeric(18,2) NOT NULL CHECK(valor>0), operador bigint NOT NULL REFERENCES usuario,
 operacao uuid NOT NULL UNIQUE
);
CREATE INDEX despesa_data ON despesa(data);
COMMIT;
