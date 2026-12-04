BEGIN;
ALTER TABLE turno ADD COLUMN fundo numeric(18,2) NOT NULL DEFAULT 0 CHECK(fundo>=0);
CREATE TABLE movimento_gaveta (
 id_movimento bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, id_turno bigint NOT NULL REFERENCES turno,
 valor numeric(18,2) NOT NULL CHECK(valor<>0), motivo text NOT NULL, operador bigint NOT NULL REFERENCES usuario,
 data timestamptz NOT NULL DEFAULT clock_timestamp(), operacao uuid NOT NULL UNIQUE
);
CREATE TABLE ajuste_pagamento (
 id_ajuste bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, id_pagamento bigint NOT NULL REFERENCES pagamento,
 id_turno bigint NOT NULL REFERENCES turno, operador bigint NOT NULL REFERENCES usuario, motivo text NOT NULL,
 anterior text NOT NULL, nova text CHECK(nova IN ('Pix','Cartão','Dinheiro')), valor numeric(18,2) NOT NULL CHECK(valor>0),
 data timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX ajuste_origem ON ajuste_pagamento(id_pagamento,id_ajuste);
CREATE VIEW lancamento_caixa AS
 SELECT id_turno, id_comanda, forma, valor, recebido_em, true AS venda FROM pagamento
 UNION ALL SELECT a.id_turno,p.id_comanda,a.anterior,-a.valor,a.data,false
 FROM ajuste_pagamento a JOIN pagamento p USING(id_pagamento)
 UNION ALL SELECT a.id_turno,p.id_comanda,a.nova,a.valor,a.data,false
 FROM ajuste_pagamento a JOIN pagamento p USING(id_pagamento) WHERE a.nova IS NOT NULL;
CREATE VIEW pagamento_atual AS
 SELECT p.*,coalesce((SELECT a.nova FROM ajuste_pagamento a WHERE a.id_pagamento=p.id_pagamento AND a.nova IS NOT NULL
 ORDER BY id_ajuste DESC LIMIT 1),p.forma) AS forma_atual,
 p.valor-coalesce((SELECT sum(a.valor) FROM ajuste_pagamento a WHERE a.id_pagamento=p.id_pagamento AND a.nova IS NULL),0) AS restante
 FROM pagamento p;
COMMIT;
